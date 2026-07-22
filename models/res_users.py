# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ResUsers(models.Model):
    _inherit = 'res.users'

    telegram_chat_id = fields.Char(
        string='Telegram Chat ID',
        help='Telegram Chat ID for sending notifications to this user.',
        copy=False,
        tracking=True,
    )

    @api.model
    def get_user_by_telegram_chat_id(self, chat_id):
        """Find user by Telegram Chat ID."""
        return self.search([('telegram_chat_id', '=', chat_id)], limit=1)

    def action_send_telegram_test_notification(self):
        """Send a test notification to the user's Telegram."""
        self.ensure_one()
        if not self.telegram_chat_id:
            raise UserError(_('Please configure your Telegram Chat ID first.'))
        
        telegram_bot = self.env['telegram.bot'].sudo()
        message = _("Test notification from Odoo 18. Your Telegram integration is working correctly!")
        
        success = telegram_bot.send_message(self.telegram_chat_id, message)
        if success:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Test notification sent successfully!'),
                    'type': 'success',
                }
            }
        else:
            raise UserError(_('Failed to send test notification. Please check your Telegram bot configuration.'))
