# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import logging
import requests
import json
from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class AIProvider(models.Model):
    _name = 'ai.provider'
    _description = 'AI Provider Configuration and Generation Log'
    _order = 'create_date desc'

    name = fields.Char(string='Request ID', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    user_id = fields.Many2one('res.users', string='User', readonly=True)
    prompt = fields.Text(string='Prompt', readonly=True)
    model_name = fields.Char(string='AI Model', readonly=True)
    response = fields.Text(string='Response', readonly=True)
    system_prompt = fields.Text(string='System Prompt', readonly=True)
    latency = fields.Float(string='Latency (s)', readonly=True)
    tokens_used = fields.Integer(string='Tokens Used', readonly=True)
    state = fields.Selection([
        ('pending', 'Pending'),
        'completed',
        ('error', 'Error'),
    ], string='State', default='pending', readonly=True)
    error_message = fields.Text(string='Error Message', readonly=True)
    create_date = fields.Datetime(string='Date', readonly=True)

    @api.model
    def get_ai_endpoint(self):
        """Get AI endpoint URL from system parameters."""
        icp = self.env['ir.config_parameter'].sudo()
        return icp.get_param('telegram_ai_connector.ai_endpoint')

    @api.model
    def get_ai_model(self):
        """Get selected AI model from system parameters."""
        icp = self.env['ir.config_parameter'].sudo()
        return icp.get_param('telegram_ai_connector.ai_model')

    @api.model
    def get_system_prompt(self):
        """Get system prompt from system parameters."""
        icp = self.env['ir.config_parameter'].sudo()
        return icp.get_param('telegram_ai_connector.system_prompt', 
                            'You are a helpful assistant for Odoo ERP system.')

    @api.model
    def is_configured(self):
        """Check if AI provider is properly configured."""
        return bool(self.get_ai_endpoint())

    def discover_models(self):
        """Discover available models from AI endpoint."""
        endpoint = self.get_ai_endpoint()
        if not endpoint:
            raise UserError(_('AI endpoint not configured. Please configure it in settings.'))
        
        models_url = f'{endpoint.rstrip("/")}/v1/models'
        
        try:
            response = requests.get(models_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            models = data.get('data', [])
            model_names = [m.get('id', '') for m in models if m.get('id')]
            
            if not model_names:
                raise UserError(_('No models found at the endpoint.'))
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Found %d available models.') % len(model_names),
                    'type': 'success',
                }
            }
            
        except requests.RequestException as e:
            raise UserError(_('Failed to discover models: %s') % str(e))

    def generate_response(self, prompt, user=None):
        """Generate AI response for the given prompt."""
        start_time = datetime.now()
        
        # Create generation log
        log = self.create({
            'name': _('New'),
            'user_id': user.id if user else False,
            'prompt': prompt,
            'model_name': self.get_ai_model(),
            'system_prompt': self.get_system_prompt(),
        })
        
        try:
            endpoint = self.get_ai_endpoint()
            model = self.get_ai_model()
            system_prompt = self.get_system_prompt()
            
            if not endpoint:
                raise UserError(_('AI endpoint not configured.'))
            
            # Prepare request payload
            payload = {
                'model': model or 'llama2',
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': prompt},
                ],
                'stream': False,
            }
            
            # Add Odoo context grounding if user is provided
            if user:
                odoo_context = self._get_odoo_context(user)
                if odoo_context:
                    payload['messages'].insert(1, {
                        'role': 'system',
                        'content': f'Odoo Context: {odoo_context}'
                    })
            
            # Make API request
            chat_url = f'{endpoint.rstrip("/")}/v1/chat/completions'
            response = requests.post(chat_url, json=payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract response
            choices = data.get('choices', [])
            if not choices:
                raise UserError(_('No response from AI model.'))
            
            ai_response = choices[0].get('message', {}).get('content', '')
            
            # Extract token usage if available
            usage = data.get('usage', {})
            tokens_used = usage.get('total_tokens', 0)
            
            # Update log
            log.write({
                'response': ai_response,
                'latency': (datetime.now() - start_time).total_seconds(),
                'tokens_used': tokens_used,
                'state': 'completed',
            })
            
            return ai_response
            
        except requests.RequestException as e:
            log.write({
                'state': 'error',
                'error_message': str(e),
            })
            _logger.error('AI generation error: %s', str(e))
            raise UserError(_('AI generation failed: %s') % str(e))
        except Exception as e:
            log.write({
                'state': 'error',
                'error_message': str(e),
            })
            _logger.error('AI generation error: %s', str(e))
            raise

    def _get_odoo_context(self, user):
        """Get Odoo context information for AI grounding."""
        context_parts = []
        
        # User information
        context_parts.append(f"User: {user.name}")
        context_parts.append(f"Company: {user.company_id.name}")
        
        # User's groups
        groups = user.groups_id.mapped('full_name')
        if groups:
            context_parts.append(f"Groups: {', '.join(groups[:5])}")  # Limit to 5 groups
        
        # Recent activity (last 5 records user has access to)
        try:
            recent_leads = self.env['crm.lead'].with_user(user).search([], limit=3, order='create_date desc')
            if recent_leads:
                context_parts.append(f"Recent leads: {', '.join(recent_leads.mapped('name'))}")
        except Exception:
            pass
        
        return '\n'.join(context_parts)

    def get_metrics(self):
        """Get AI generation metrics for dashboard."""
        logs = self.search([('create_date', '>=', fields.Datetime.now().replace(hour=0, minute=0, second=0))])
        
        return {
            'total_requests': len(logs),
            'successful_requests': len(logs.filtered(lambda l: l.state == 'completed')),
            'failed_requests': len(logs.filtered(lambda l: l.state == 'error')),
            'average_latency': logs.filtered(lambda l: l.latency).mapped('latency') and \
                sum(logs.filtered(lambda l: l.latency).mapped('latency')) / \
                len(logs.filtered(lambda l: l.latency)) or 0,
            'total_tokens': sum(logs.mapped('tokens_used')),
        }
