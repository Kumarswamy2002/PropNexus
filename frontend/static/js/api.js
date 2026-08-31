/**
 * PropNexus REST API Service Client
 */

const API = {
  baseUrl: '/api/v1',
  token: localStorage.getItem('propnexus_token') || '',

  setToken(token) {
    this.token = token;
    if (token) localStorage.setItem('propnexus_token', token);
    else localStorage.removeItem('propnexus_token');
  },

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      ...(this.token ? { 'Authorization': `Bearer ${this.token}` } : {}),
      ...(options.headers || {})
    };

    try {
      const response = await fetch(url, { ...options, headers });
      if (!response.ok) {
        const errData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(errData.detail || `API Error (${response.status})`);
      }
      return await response.json();
    } catch (err) {
      console.error(`[API ERROR] ${options.method || 'GET'} ${endpoint}:`, err);
      throw err;
    }
  },

  // Auth & Persona Switcher
  async getDemoUsers() {
    return this.request('/auth/users');
  },
  async switchUser(userId) {
    return this.request('/auth/switch-user', {
      method: 'POST',
      body: JSON.stringify({ user_id: userId })
    });
  },

  // Analytics
  async getExecutiveSummary() {
    return this.request('/analytics/dashboard');
  },
  async getLeadFunnel() {
    return this.request('/analytics/sales-funnel');
  },

  // Leads & Deduplication
  async getLeads(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/leads${query ? '?' + query : ''}`);
  },
  async getLead(id) {
    return this.request(`/leads/${id}`);
  },
  async createLead(data) {
    return this.request('/leads', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  async updateLead(id, data) {
    return this.request(`/leads/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    });
  },
  async addLeadActivity(leadId, activity) {
    return this.request(`/leads/${leadId}/activities`, {
      method: 'POST',
      body: JSON.stringify(activity)
    });
  },
  async detectDuplicates(phone, email, leadId) {
    return this.request('/leads/duplicates/scan');
  },
  async mergeLeads(primaryLeadId, secondaryLeadId) {
    return this.request('/leads/merge', {
      method: 'POST',
      body: JSON.stringify({
        primary_lead_id: primaryLeadId,
        secondary_lead_id: secondaryLeadId
      })
    });
  },

  // Customers & 360
  async getCustomers() {
    return this.request('/customers');
  },
  async getCustomer360(id) {
    return this.request(`/customers/${id}/360`);
  },
  async addCustomerTimeline(customerId, data) {
    return this.request(`/customers/${customerId}/timeline`, {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },

  // Properties & Inventory
  async getDevelopers() {
    return this.request('/properties/developers');
  },
  async getProjects() {
    return this.request('/properties/projects');
  },
  async getProjectDetails(id) {
    return this.request(`/properties/projects/${id}`);
  },
  async getUnits(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/inventory/units${query ? '?' + query : ''}`);
  },
  async holdUnit(unitId, userId, customerId, durationMinutes = 30) {
    return this.request('/inventory/hold', {
      method: 'POST',
      body: JSON.stringify({
        unit_id: unitId,
        held_by_user_id: userId,
        customer_id: customerId,
        duration_minutes: durationMinutes
      })
    });
  },
  async releaseHold(unitId, userId, force = false) {
    return this.request('/inventory/release-hold', {
      method: 'POST',
      body: JSON.stringify({
        unit_id: unitId,
        user_id: userId,
        force: force
      })
    });
  },
  async getActiveHolds() {
    return this.request('/inventory/holds/active');
  },

  // Matching & Cost Sheets
  async getUnitMatches(customerId) {
    return this.request(`/matching/recommendations/${customerId}`);
  },
  async compareUnits(unitIds) {
    return this.request('/matching/compare', {
      method: 'POST',
      body: JSON.stringify({ unit_ids: unitIds })
    });
  },
  async calculateCostSheet(unitId, discount = 0, parkingCount = 1) {
    return this.request('/bookings/quotation', {
      method: 'POST',
      body: JSON.stringify({
        unit_id: unitId,
        discount_amount: discount,
        custom_parking_count: parkingCount
      })
    });
  },

  // Pipeline & Opportunities
  async getOpportunities() {
    return this.request('/pipeline/opportunities');
  },
  async updateOpportunityStage(id, stage, lostReason = null) {
    return this.request(`/pipeline/opportunities/${id}/stage`, {
      method: 'PUT',
      body: JSON.stringify({
        stage: stage,
        lost_reason: lostReason
      })
    });
  },
  async getFollowUps() {
    return this.request('/pipeline/follow-ups');
  },
  async getTasks() {
    return this.request('/pipeline/tasks');
  },

  // Site Visits
  async getSiteVisits() {
    return this.request('/site-visits');
  },
  async createSiteVisit(data) {
    return this.request('/site-visits', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  async updateSiteVisit(id, data) {
    return this.request(`/site-visits/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data)
    });
  },

  // Bookings & Finance
  async getBookings() {
    return this.request('/bookings');
  },
  async createBooking(data) {
    return this.request('/bookings', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },
  async getAgreementPreview(bookingId) {
    return this.request(`/bookings/${bookingId}/agreement`);
  },
  async getMilestones(bookingId = null) {
    return this.request('/finance/transactions');
  },
  async getTransactions() {
    return this.request('/finance/transactions');
  },
  async recordPayment(data) {
    return this.request('/finance/transactions', {
      method: 'POST',
      body: JSON.stringify(data)
    });
  },

  // Partners & Commissions
  async getBrokers() {
    return this.request('/partners/brokers');
  },
  async getCommissions() {
    return this.request('/commissions');
  },

  // Workflows, Documents, Audit
  async getWorkflowRules() {
    return this.request('/workflows/rules');
  },
  async toggleWorkflowRule(id) {
    return this.request(`/workflows/rules/${id}/toggle`, {
      method: 'POST'
    });
  },
  async getDocuments() {
    return this.request('/documents');
  },
  async getAuditLogs(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/audit/logs${query ? '?' + query : ''}`);
  },
  async getNotifications() {
    return this.request('/notifications');
  }
};

window.API = API;
