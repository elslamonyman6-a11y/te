# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

import logging
import hmac
import hashlib
from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class TelegramWebhookController(http.Controller):
    """Controller to handle Telegram webhook events."""

    @http.route('/telegram/webhook', type='json', auth='none', methods=['POST'], csrf=False)
    def telegram_webhook(self, **kwargs):
        """Handle incoming Telegram webhook events."""
        try:
            # Verify webhook signature if secret is configured
            telegram_bot = request.env['telegram.bot'].sudo()
            secret = telegram_bot.get_webhook_secret()
            
            if secret:
                # Get signature from headers
                signature = request.httprequest.headers.get('X-Telegram-Bot-Api-Secret-Token')
                if signature != secret:
                    _logger.warning('Invalid webhook signature')
                    return {'status': 'error', 'message': 'Invalid signature'}
            
            # Process the webhook event
            event_data = request.jsonrequest
            
            if not event_data:
                _logger.warning('Empty webhook payload')
                return {'status': 'error', 'message': 'Empty payload'}
            
            # Process event asynchronously
            request.env.cr.commit()  # Commit before async processing
            telegram_bot.process_webhook_event(event_data)
            
            return {'status': 'success'}
            
        except Exception as e:
            _logger.error('Telegram webhook error: %s', str(e))
            return {'status': 'error', 'message': str(e)}

    @http.route('/telegram/metrics', type='json', auth='user', methods=['GET'])
    def telegram_metrics(self, **kwargs):
        """Get live metrics for the dashboard."""
        try:
            telegram_bot = request.env['telegram.bot']
            ai_provider = request.env['ai.provider']
            
            # Get Telegram metrics
            telegram_events = telegram_bot.search([
                ('create_date', '>=', request.env.cr.timestamp.replace(hour=0, minute=0, second=0))
            ])
            
            telegram_metrics = {
                'total_events': len(telegram_events),
                'processed_events': len(telegram_events.filtered(lambda e: e.state == 'processed')),
                'error_events': len(telegram_events.filtered(lambda e: e.state == 'error')),
                'average_processing_time': telegram_events.filtered(lambda e: e.processing_time).mapped('processing_time') and \
                    sum(telegram_events.filtered(lambda e: e.processing_time).mapped('processing_time')) / \
                    len(telegram_events.filtered(lambda e: e.processing_time)) or 0,
            }
            
            # Get AI metrics
            ai_metrics = ai_provider.get_metrics()
            
            # Get server metrics
            try:
                import psutil
                server_metrics = {
                    'cpu_percent': psutil.cpu_percent(interval=1),
                    'memory_percent': psutil.virtual_memory().percent,
                    'disk_percent': psutil.disk_usage('/').percent,
                }
            except ImportError:
                server_metrics = {
                    'cpu_percent': 0,
                    'memory_percent': 0,
                    'disk_percent': 0,
                }
            
            return {
                'telegram': telegram_metrics,
                'ai': ai_metrics,
                'server': server_metrics,
            }
            
        except Exception as e:
            _logger.error('Metrics error: %s', str(e))
            return {'error': str(e)}
