/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";

export class TelegramDashboard extends Component {
    static template = "telegram_ai_connector.DashboardTemplate";

    setup() {
        this.orm = useService("orm");
        this.http = useService("http");
        this.state = useState({
            telegram: {
                total_events: 0,
                processed_events: 0,
                error_events: 0,
                average_processing_time: 0,
            },
            ai: {
                total_requests: 0,
                successful_requests: 0,
                failed_requests: 0,
                average_latency: 0,
                total_tokens: 0,
            },
            server: {
                cpu_percent: 0,
                memory_percent: 0,
                disk_percent: 0,
            },
            loading: true,
            error: null,
        });

        onWillStart(async () => {
            await this.loadMetrics();
            // Auto-refresh every 30 seconds
            this.refreshInterval = setInterval(() => this.loadMetrics(), 30000);
        });
    }

    async loadMetrics() {
        try {
            this.state.loading = true;
            const response = await this.http.get("/telegram/metrics");
            
            if (response.error) {
                this.state.error = response.error;
            } else {
                this.state.telegram = response.telegram;
                this.state.ai = response.ai;
                this.state.server = response.server;
                this.state.error = null;
            }
        } catch (error) {
            this.state.error = error.message;
        } finally {
            this.state.loading = false;
        }
    }

    get telegramSuccessRate() {
        const total = this.state.telegram.total_events;
        if (total === 0) return 0;
        return ((this.state.telegram.processed_events / total) * 100).toFixed(1);
    }

    get aiSuccessRate() {
        const total = this.state.ai.total_requests;
        if (total === 0) return 0;
        return ((this.state.ai.successful_requests / total) * 100).toFixed(1);
    }

    willUnmount() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
    }
}

registry.category("actions").add("telegram_ai_connector.dashboard", TelegramDashboard);
