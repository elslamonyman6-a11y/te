# -*- coding: utf-8 -*-
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).

{
    'name': 'Telegram AI Connector',
    'version': '18.0.1.0.0',
    'category': 'Tools',
    'summary': 'Integrate Telegram bot with AI model routing and live metrics',
    'description': """
Telegram AI Connector for Odoo 18
==================================
This module provides seamless integration between Odoo 18 and Telegram bots
with AI model routing, live metrics dashboard, and user notification dispatches.

Key Features:
* User-Telegram binding via telegram_chat_id field
* Odoo chatter notification routing to Telegram
* AI endpoint integration (Ollama, vLLM, OpenAI-compatible)
* Interactive Telegram bot with inline keyboards
* Dynamic CRUD operations via Telegram
* OWL 3 live metrics dashboard
* Strict Odoo ACL enforcement for Telegram commands
""",
    'author': 'OCA',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/telegram_security.xml',
        'security/ir.model.access.csv',
        'views/res_users_views.xml',
        'views/res_config_settings_views.xml',
        'views/telegram_menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'telegram_ai_connector/static/src/js/telegram_dashboard.js',
            'telegram_ai_connector/static/src/xml/telegram_dashboard.xml',
        ],
    },
    'installable': True,
    'application': True,
}
