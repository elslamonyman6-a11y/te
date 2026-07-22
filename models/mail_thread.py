# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import models, api


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    def _notify_thread(self, message, message_vals, msg_kwargs):
        """Override to send Telegram notifications."""
        # Call parent method first for standard notification handling
        result = super()._notify_thread(message, message_vals, msg_kwargs)
        
        # Send Telegram notifications
        self._send_telegram_notifications(message, message_vals)
        
        return result

    def _send_telegram_notifications(self, message, message_vals):
        """Send notifications to Telegram for recipients with chat_id configured."""
        telegram_bot = self.env['telegram.bot'].sudo()
        
        # Get recipients from message
        partners = message.partner_ids
        if not partners:
            return
        
        # Filter partners with telegram_chat_id
        telegram_partners = partners.filtered(lambda p: p.telegram_chat_id)
        
        for partner in telegram_partners:
            # Prepare notification message
            notification_body = self._prepare_telegram_message(message, partner)
            
            # Send via Telegram
            telegram_bot.send_message(partner.telegram_chat_id, notification_body)

    def _prepare_telegram_message(self, message, partner):
        """Prepare the notification message for Telegram."""
        model_name = self._description
        record_name = self.display_name if hasattr(self, 'display_name') else str(self.id)
        author = message.author_id.name if message.author_id else _('System')
        
        body = f"""
📬 <b>New Notification</b>
📋 <b>Model:</b> {model_name}
📝 <b>Record:</b> {record_name}
👤 <b>From:</b> {author}

{message.body}
"""
        return body.strip()
