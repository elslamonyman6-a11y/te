.. image:: https://img.shields.io/badge/licence-LGPL--3-blue.svg
   :target: https://www.gnu.org/licenses/lgpl-3.0-standalone.html
   :alt: License: LGPL-3

===========================
Telegram AI Connector
===========================

Telegram AI Connector for Odoo 18 provides seamless integration between Odoo ERP and Telegram bots with AI model routing, live metrics dashboard, and user notification dispatches.

.. image:: https://img.shields.io/badge/Odoo-18.0-blue.svg
   :target: https://www.odoo.com
   :alt: Odoo Version

Key Features
============

* **User-Telegram Binding**: Extend `res.partner` and `res.users` with `telegram_chat_id` for direct notification routing
* **Odoo Chatter Integration**: Override `_notify_thread` to route system chatter/notifications to Telegram
* **Strict ACL Enforcement**: All Telegram commands execute under authenticated user context with standard Odoo access rights
* **AI Endpoint Integration**: Configure AI providers (Ollama, vLLM, OpenAI-compatible) with model auto-discovery
* **Interactive Bot Engine**: Inline keyboard menus, dynamic CRUD operations, and command-based workflows
* **Live Metrics Dashboard**: OWL 3 dashboard showing webhook throughput, AI latencies, and server resources

Installation
============

1. Copy the `telegram_ai_connector` folder to your Odoo addons directory
2. Update your addons list: `./odoo-bin -d your_database --addons-path=/path/to/addons -i base --stop-after-init`
3. Install the module from Apps menu or via command: `./odoo-bin -d your_database -i telegram_ai_connector`
4. Configure the module in Settings > General Settings > Telegram AI

Configuration
=============

Telegram Bot Setup
------------------

1. Create a Telegram bot via @BotFather on Telegram
2. Copy the bot token and paste it in Odoo settings
3. Set a webhook secret for signature verification
4. Click "Set Webhook" to configure the Telegram webhook URL
5. Test the connection with "Test Connection" button

User Account Linking
--------------------

1. Users must configure their Telegram Chat ID in their user preferences
2. Navigate to Settings > Users & Companies > Users > select user > Telegram tab
3. Enter the Telegram Chat ID (obtain via @userinfobot or similar)
4. Click "Send Test Notification" to verify the connection

AI Provider Setup
-----------------

1. Install and run an AI provider (Ollama, vLLM, or OpenAI-compatible)
2. Enter the endpoint URL (e.g., `http://localhost:11434` for Ollama)
3. Click "Discover Models" to fetch available models
4. Select a model from the dropdown
5. Configure the system prompt for AI grounding
6. Test the connection with "Test AI Connection"

Usage
=====

Telegram Commands
-----------------

* `/start` - Show welcome message and main menu
* `/menu` - Display the interactive menu
* `/search [model] [query]` - Search Odoo records (e.g., `/search res.partner John`)
* `/create [model]` - Create new records (e.g., `/create crm.lead`)

Inline Keyboards
----------------

The bot provides interactive inline keyboards for:
* Main menu navigation
* Record search and selection
* Quick record creation
* Context-sensitive actions

Odoo Chatter Notifications
---------------------------

When a user has their `telegram_chat_id` configured:
* All chatter notifications are automatically routed to Telegram
* Messages include model name, record reference, and author
* HTML formatting is supported for rich notifications

Access Control
==============

The module enforces strict Odoo ACL:

* Telegram commands execute under the linked user's context
* Standard Odoo model access rights apply (`ir.model.access.csv`)
* Users can only list, create, or edit records they have access to
* Record-level security rules are respected

Security Considerations
=======================

* Webhook signature verification using secret token
* All Telegram operations require linked Odoo user account
* User context enforcement prevents privilege escalation
* Password fields for sensitive configuration (bot token, webhook secret)
* Public webhook route with authentication via signature check

Dependencies
============

* Odoo 18.0
* Python 3.12
* `requests` library (usually included in Odoo)
* `psutil` library (optional, for server metrics)

Install Python dependencies:

.. code-block:: bash

pip install requests psutil

Troubleshooting
===============

Webhook Not Receiving Events
-----------------------------

* Verify the webhook URL is correctly set in Telegram Bot API
* Check the webhook secret matches in both Telegram and Odoo
* Ensure your Odoo instance is publicly accessible
* Check Odoo logs for webhook processing errors

AI Generation Failing
---------------------

* Verify the AI endpoint is accessible from Odoo server
* Check the model name is correct and available
* Test the endpoint with curl or Postman
* Review AI generation logs in the dashboard

Notifications Not Sending
-------------------------

* Verify user has configured their Telegram Chat ID
* Check the bot token is valid and not expired
* Ensure the user has started a conversation with the bot
* Review telegram.bot event logs for errors

Development
===========

Module Structure
----------------

::

    telegram_ai_connector/
    ├── __init__.py
    ├── __manifest__.py
    ├── security/
    │   ├── telegram_security.xml
    │   └── ir.model.access.csv
    ├── models/
    │   ├── __init__.py
    │   ├── res_partner.py
    │   ├── res_users.py
    │   ├── mail_thread.py
    │   ├── telegram_bot.py
    │   ├── ai_provider.py
    │   └── res_config_settings.py
    ├── controllers/
    │   ├── __init__.py
    │   └── main.py
    ├── views/
    │   ├── res_users_views.xml
    │   ├── res_config_settings_views.xml
    │   └── telegram_menu_views.xml
    ├── static/
    │   └── src/
    │       ├── js/
    │       │   └── telegram_dashboard.js
    │       └── xml/
    │           └── telegram_dashboard.xml
    └── README.rst

Testing
-------

Run tests with:

.. code-block:: bash

./odoo-bin -d test_database --test-enable --stop-after-init -i telegram_ai_connector

Credits
=======

Contributors
------------

* OCA (Odoo Community Association)

Maintainer
----------

This module is maintained by the OCA.

OCA, or the Odoo Community Association, is a nonprofit organization whose mission is to support the collaborative development of Odoo features and promote its widespread use.

To contribute to this module, please visit https://github.com/OCA/telegram.

License
=======

This module is licensed under LGPL-3.

.. image:: https://img.shields.io/badge/licence-LGPL--3-blue.svg
   :target: https://www.gnu.org/licenses/lgpl-3.0-standalone.html
   :alt: License: LGPL-3
