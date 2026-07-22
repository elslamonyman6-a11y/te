# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Telegram Settings
    telegram_bot_token = fields.Char(
        string='Telegram Bot Token',
        config_parameter='telegram_ai_connector.bot_token',
        help='Telegram Bot Token from @BotFather',
    )
    telegram_webhook_secret = fields.Char(
        string='Webhook Secret',
        config_parameter='telegram_ai_connector.webhook_secret',
        help='Secret for webhook signature verification',
    )
    telegram_webhook_url = fields.Char(
        string='Webhook URL',
        compute='_compute_telegram_webhook_url',
        help='URL to configure in Telegram Bot API',
    )

    # AI Provider Settings
    ai_endpoint = fields.Char(
        string='AI Endpoint',
        config_parameter='telegram_ai_connector.ai_endpoint',
        help='AI Provider Endpoint (e.g., http://localhost:11434 for Ollama)',
    )
    ai_model = fields.Char(
        string='AI Model',
        config_parameter='telegram_ai_connector.ai_model',
        help='AI Model name (e.g., llama2, mistral)',
    )
    ai_system_prompt = fields.Text(
        string='System Prompt',
        config_parameter='telegram_ai_connector.system_prompt',
        help='System prompt for AI model grounding',
        default='You are a helpful assistant for Odoo ERP system.',
    )

    @api.depends('telegram_bot_token')
    def _compute_telegram_webhook_url(self):
        """Compute the webhook URL for Telegram configuration."""
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        for record in self:
            if base_url and record.telegram_bot_token:
                record.telegram_webhook_url = f'{base_url}/telegram/webhook'
            else:
                record.telegram_webhook_url = ''

    def action_set_telegram_webhook(self):
        """Set the Telegram webhook via API."""
        self.ensure_one()
        if not self.telegram_bot_token:
            raise UserError(_('Please configure Telegram Bot Token first.'))
        
        if not self.telegram_webhook_url:
            raise UserError(_('Webhook URL could not be computed. Check web.base.url parameter.'))
        
        import requests
        url = f'https://api.telegram.org/bot{self.telegram_bot_token}/setWebhook'
        payload = {
            'url': self.telegram_webhook_url,
            'secret_token': self.telegram_webhook_secret or 'odoo_telegram',
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            result = response.json()
            
            if result.get('ok'):
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Telegram webhook configured successfully!'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('Telegram API error: %s') % result.get('description', 'Unknown error'))
                
        except Exception as e:
            raise UserError(_('Failed to set webhook: %s') % str(e))

    def action_discover_ai_models(self):
        """Discover available AI models."""
        self.ensure_one()
        ai_provider = self.env['ai.provider'].sudo()
        return ai_provider.discover_models()

    def action_test_telegram_connection(self):
        """Test Telegram bot connection."""
        self.ensure_one()
        if not self.telegram_bot_token:
            raise UserError(_('Please configure Telegram Bot Token first.'))
        
        import requests
        url = f'https://api.telegram.org/bot{self.telegram_bot_token}/getMe'
        
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            result = response.json()
            
            if result.get('ok'):
                bot_info = result.get('result', {})
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Connected to bot: @%s') % bot_info.get('username', 'unknown'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('Telegram API error: %s') % result.get('description', 'Unknown error'))
                
        except Exception as e:
            raise UserError(_('Failed to connect to Telegram: %s') % str(e))

    def action_test_ai_connection(self):
        """Test AI provider connection."""
        self.ensure_one()
        if not self.ai_endpoint:
            raise UserError(_('Please configure AI Endpoint first.'))
        
        ai_provider = self.env['ai.provider'].sudo()
        try:
            response = ai_provider.generate_response('Hello, this is a test connection.')
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('AI connection successful. Response: %s') % (response[:50] + '...' if len(response) > 50 else response),
                    'type': 'success',
                }
            }
        except Exception as e:
            raise UserError(_('Failed to connect to AI: %s') % str(e))
