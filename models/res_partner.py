# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

from odoo import models, fields


class ResPartner(models.Model):
    _inherit = 'res.partner'

    telegram_chat_id = fields.Char(
        string='Telegram Chat ID',
        help='Telegram Chat ID for sending notifications to this contact.',
        copy=False,
        tracking=True,
    )

    _sql_constraints = [
        ('telegram_chat_id_unique', 'UNIQUE(telegram_chat_id)', 
         'Telegram Chat ID must be unique per contact.')
    ]
