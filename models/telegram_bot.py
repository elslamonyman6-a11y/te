# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import logging
import requests
import json
from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class TelegramBot(models.Model):
    _name = 'telegram.bot'
    _description = 'Telegram Bot Configuration and Event Log'
    _order = 'create_date desc'

    name = fields.Char(string='Event ID', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    chat_id = fields.Char(string='Chat ID', readonly=True, help='Telegram Chat ID of the user')
    user_id = fields.Many2one('res.users', string='Odoo User', readonly=True, help='Linked Odoo user')
    message_text = fields.Text(string='Message', readonly=True)
    callback_data = fields.Char(string='Callback Data', readonly=True)
    event_type = fields.Selection([
        ('message', 'Message'),
        ('callback', 'Callback Query'),
        ('command', 'Command'),
    ], string='Event Type', readonly=True)
    state = fields.Selection([
        ('pending', 'Pending'),
        ('processed', 'Processed'),
        ('error', 'Error'),
    ], string='State', default='pending', readonly=True)
    response_text = fields.Text(string='Response', readonly=True)
    error_message = fields.Text(string='Error Message', readonly=True)
    processing_time = fields.Float(string='Processing Time (s)', readonly=True)
    create_date = fields.Datetime(string='Date', readonly=True)

    @api.model
    def get_bot_token(self):
        """Get Telegram bot token from system parameters."""
        icp = self.env['ir.config_parameter'].sudo()
        return icp.get_param('telegram_ai_connector.bot_token')

    @api.model
    def get_webhook_secret(self):
        """Get webhook secret for signature verification."""
        icp = self.env['ir.config_parameter'].sudo()
        return icp.get_param('telegram_ai_connector.webhook_secret')

    def send_message(self, chat_id, text, parse_mode='HTML', reply_markup=None):
        """Send message via Telegram Bot API."""
        token = self.get_bot_token()
        if not token:
            _logger.error('Telegram bot token not configured')
            return False
        
        url = f'https://api.telegram.org/bot{token}/sendMessage'
        payload = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': parse_mode,
        }
        if reply_markup:
            payload['reply_markup'] = json.dumps(reply_markup)
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            result = response.json()
            return result.get('ok', False)
        except requests.RequestException as e:
            _logger.error('Telegram API error: %s', str(e))
            return False

    def send_inline_keyboard(self, chat_id, text, buttons):
        """Send message with inline keyboard."""
        reply_markup = {
            'inline_keyboard': buttons
        }
        return self.send_message(chat_id, text, reply_markup=reply_markup)

    def process_webhook_event(self, event_data):
        """Process incoming webhook event from Telegram."""
        start_time = datetime.now()
        
        # Create event log
        event = self.create({
            'name': _('New'),
            'chat_id': str(event_data.get('message', {}).get('from', {}).get('id', 
                                                event_data.get('callback_query', {}).get('from', {}).get('id'))),
            'event_type': self._determine_event_type(event_data),
        })
        
        try:
            # Resolve user
            user = self.env['res.users'].get_user_by_telegram_chat_id(event.chat_id)
            event.user_id = user.id if user else False
            
            if not user:
                event.state = 'error'
                event.error_message = _('User not found. Please link your Telegram account in Odoo.')
                self.send_message(event.chat_id, _('❌ User not found. Please link your Telegram account in Odoo settings.'))
                return event
            
            # Process event with user context
            with self.env.su():
                response = self.with_user(user).process_event_logic(event_data, event)
            
            event.state = 'processed'
            event.response_text = response
            event.processing_time = (datetime.now() - start_time).total_seconds()
            
        except Exception as e:
            event.state = 'error'
            event.error_message = str(e)
            _logger.error('Telegram webhook processing error: %s', str(e))
            self.send_message(event.chat_id, f'❌ Error: {str(e)}')
        
        return event

    def _determine_event_type(self, event_data):
        """Determine event type from webhook data."""
        if 'message' in event_data:
            if 'text' in event_data['message']:
                text = event_data['message']['text']
                if text.startswith('/'):
                    return 'command'
            return 'message'
        elif 'callback_query' in event_data:
            return 'callback'
        return 'message'

    def process_event_logic(self, event_data, event_log):
        """Process event logic with user context for ACL enforcement."""
        event_type = event_log.event_type
        
        if event_type == 'command':
            return self._process_command(event_data, event_log)
        elif event_type == 'callback':
            return self._process_callback(event_data, event_log)
        elif event_type == 'message':
            return self._process_message(event_data, event_log)
        
        return _('Unknown event type')

    def _process_command(self, event_data, event_log):
        """Process Telegram commands."""
        message = event_data.get('message', {})
        text = message.get('text', '').strip()
        chat_id = event_log.chat_id
        
        if text == '/start':
            return self._handle_start(chat_id, event_log.user_id)
        elif text == '/menu':
            return self._handle_menu(chat_id, event_log.user_id)
        elif text.startswith('/search'):
            return self._handle_search(chat_id, text, event_log.user_id)
        elif text.startswith('/create'):
            return self._handle_create(chat_id, text, event_log.user_id)
        else:
            return self._handle_unknown_command(chat_id)

    def _handle_start(self, chat_id, user):
        """Handle /start command."""
        welcome_msg = f"""
👋 <b>Welcome to Odoo 18 Telegram Bot</b>

Hello {user.name}! You are connected to Odoo.

Available commands:
/start - Show this welcome message
/menu - Show main menu
/search [model] [query] - Search records
/create [model] - Create new record

Use the menu below to navigate:
"""
        buttons = [
            [
                {'text': '📋 Main Menu', 'callback_data': 'menu_main'},
            ],
            [
                {'text': '🔍 Search Records', 'callback_data': 'menu_search'},
                {'text': '➕ Create Record', 'callback_data': 'menu_create'},
            ],
        ]
        self.send_inline_keyboard(chat_id, welcome_msg.strip(), buttons)
        return _('Start command processed')

    def _handle_menu(self, chat_id, user):
        """Handle /menu command."""
        return self._handle_start(chat_id, user)

    def _handle_search(self, chat_id, text, user):
        """Handle /search command."""
        parts = text.split(' ', 2)
        if len(parts) < 3:
            self.send_message(chat_id, '❌ Usage: /search [model] [query]\nExample: /search res.partner John')
            return _('Invalid search command')
        
        model_name = parts[1]
        query = parts[2]
        
        # Check if user has access to the model
        if not user.has_group('base.group_user'):
            self.send_message(chat_id, '❌ You do not have permission to search records.')
            return _('Access denied')
        
        try:
            # Search with user context for ACL enforcement
            Model = self.env[model_name].with_user(user)
            if not Model.check_access_rights('read', raise_exception=False):
                self.send_message(chat_id, f'❌ No access to model {model_name}')
                return _('Access denied to model')
            
            records = Model.search([('name', 'ilike', query)], limit=5)
            if not records:
                self.send_message(chat_id, f'❌ No records found for "{query}" in {model_name}')
                return _('No records found')
            
            response = f'🔍 <b>Search Results ({model_name})</b>\n\n'
            for record in records:
                response += f'• {record.display_name}\n'
            
            self.send_message(chat_id, response)
            return _('Search completed')
            
        except Exception as e:
            self.send_message(chat_id, f'❌ Error: {str(e)}')
            return _('Search failed')

    def _handle_create(self, chat_id, text, user):
        """Handle /create command."""
        parts = text.split(' ', 1)
        if len(parts) < 2:
            self.send_message(chat_id, '❌ Usage: /create [model]\nExample: /create crm.lead')
            return _('Invalid create command')
        
        model_name = parts[1]
        
        # Check if user has access to the model
        if not user.has_group('base.group_user'):
            self.send_message(chat_id, '❌ You do not have permission to create records.')
            return _('Access denied')
        
        try:
            Model = self.env[model_name].with_user(user)
            if not Model.check_access_rights('create', raise_exception=False):
                self.send_message(chat_id, f'❌ No access to create in model {model_name}')
                return _('Access denied to model')
            
            # For simplicity, create a basic record
            if model_name == 'crm.lead':
                lead = Model.create({
                    'name': 'Lead from Telegram',
                    'description': 'Created via Telegram bot',
                })
                self.send_message(chat_id, f'✅ Lead created: {lead.display_name}')
                return _('Lead created')
            else:
                self.send_message(chat_id, f'❌ Model {model_name} not supported for quick creation')
                return _('Model not supported')
            
        except Exception as e:
            self.send_message(chat_id, f'❌ Error: {str(e)}')
            return _('Create failed')

    def _handle_unknown_command(self, chat_id):
        """Handle unknown commands."""
        self.send_message(chat_id, '❌ Unknown command. Use /start to see available commands.')
        return _('Unknown command')

    def _process_callback(self, event_data, event_log):
        """Process callback queries from inline keyboards."""
        callback_query = event_data.get('callback_query', {})
        callback_data = callback_query.get('data', '')
        chat_id = event_log.chat_id
        
        if callback_data == 'menu_main':
            return self._handle_start(chat_id, event_log.user_id)
        elif callback_data == 'menu_search':
            self.send_message(chat_id, '🔍 To search, use: /search [model] [query]')
            return _('Search menu shown')
        elif callback_data == 'menu_create':
            self.send_message(chat_id, '➕ To create, use: /create [model]')
            return _('Create menu shown')
        else:
            self.send_message(chat_id, '❌ Unknown action')
            return _('Unknown callback')

    def _process_message(self, event_data, event_log):
        """Process regular text messages."""
        message = event_data.get('message', {})
        text = message.get('text', '').strip()
        chat_id = event_log.chat_id
        
        if text:
            # Try to process with AI if available
            ai_provider = self.env['ai.provider'].sudo()
            if ai_provider.is_configured():
                try:
                    response = ai_provider.generate_response(text, event_log.user_id)
                    self.send_message(chat_id, response)
                    return _('Message processed with AI')
                except Exception as e:
                    _logger.error('AI processing error: %s', str(e))
            
            # Fallback response
            self.send_message(chat_id, f'💬 You said: {text}\nUse /start to see available commands.')
            return _('Message processed')
        
        return _('Empty message')
