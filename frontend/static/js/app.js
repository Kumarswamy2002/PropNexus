/**
 * PropNexus Single Page Application - Core Engine & Interactive UI
 */

const App = {
  state: {
    currentUser: null,
    allUsers: [],
    currentView: 'dashboard',
    projects: [],
    activeHolds: {},
    leads: [],
    customers: [],
    units: [],
    selectedProject: null,
    selectedTower: null,
    selectedLead: null,
    selectedCustomer: null,
    selectedUnit: null,
    charts: {},
    holdInterval: null
  },

  async init() {
    console.log("[PropNexus] Initializing Enterprise Real Estate CRM Platform...");
    
    // Load Demo Users & Set Default Persona
    try {
      this.state.allUsers = await API.getDemoUsers();
      // Default to Alexander Wright (Super Admin) or Vikram Malhotra (Org Admin)
      const defaultUser = this.state.allUsers.find(u => u.role === 'SUPER_ADMIN') || this.state.allUsers[0];
      if (defaultUser) {
        await this.switchPersona(defaultUser.id, false);
      }
    } catch (e) {
      console.warn("Could not fetch demo users:", e);
    }

    // Set up global navigation listeners
    this.setupEventListeners();

    // Start Real-Time Hold Countdown Poller (1-sec tick)
    this.startHoldDaemon();

    // Render Initial View
    this.navigate('dashboard');
  },

  async switchPersona(userId, triggerRender = true) {
    try {
      const res = await API.switchUser(userId);
      API.setToken(res.access_token);
      this.state.currentUser = res.user;
      this.updatePersonaUI();
      Utils.showToast(`Active Persona switched to ${res.user.full_name} (${res.user.role})`, 'success');
      
      // If switching to Customer, auto-navigate to Customer Portal
      if (res.user.role === 'CUSTOMER') {
        this.navigate('customer-portal');
      } else if (res.user.role === 'SALES_AGENT') {
        this.navigate('agent-workspace');
      } else if (triggerRender) {
        this.navigate(this.state.currentView);
      }
    } catch (err) {
      Utils.showToast(`Failed to switch persona: ${err.message}`, 'error');
    }
  },

  updatePersonaUI() {
    const u = this.state.currentUser;
    if (!u) return;
    const nameEl = document.getElementById('current-persona-name');
    const roleEl = document.getElementById('current-persona-role');
    const avatarEl = document.getElementById('current-persona-avatar');
    
    if (nameEl) nameEl.textContent = u.full_name.split(' ')[0] + ' ' + (u.full_name.split(' ')[1] || '');
    if (roleEl) roleEl.textContent = u.role.replace('_', ' ');
    if (avatarEl) avatarEl.textContent = u.full_name.charAt(0);
  },

  setupEventListeners() {
    // Navigation items
    document.querySelectorAll('.nav-item[data-view]').forEach(item => {
      item.addEventListener('click', (e) => {
        const view = item.getAttribute('data-view');
        this.navigate(view);
      });
    });

    // Persona Selector Click -> Open Switcher Modal
    const personaBtn = document.getElementById('persona-switcher-btn');
    if (personaBtn) {
      personaBtn.addEventListener('click', () => this.openPersonaModal());
    }

    // Global Search
    const searchInput = document.getElementById('global-search-input');
    if (searchInput) {
      searchInput.addEventListener('input', (e) => this.handleGlobalSearch(e.target.value));
    }
  },

  navigate(viewName) {
    this.state.currentView = viewName;

    // Update active nav styling
    document.querySelectorAll('.nav-item').forEach(el => {
      el.classList.toggle('active', el.getAttribute('data-view') === viewName);
    });

    // Update view header title
    const titleMap = {
      'dashboard': { title: 'Executive & Operations BI', sub: 'Real-time sales velocity, pipeline values, and project inventory status' },
      'leads': { title: 'Lead Intelligence & Deduplication', sub: 'Omnichannel ingestion, AI scoring breakdown & 1-click merge' },
      'customer-360': { title: 'Customer 360 & Relationship Vault', sub: 'Unified journey timeline, requirements, visits & financial ledger' },
      'projects': { title: 'Developer & Project Portfolio', sub: '5-tier hierarchy: Developers, Projects, Towers, Specifications & Pricing' },
      'inventory': { title: 'Interactive Inventory & Hold Locking', sub: 'Live 2D Floor Matrix with race-condition-proof concurrency locks' },
      'matching': { title: 'Algorithmic Property Matcher', sub: 'Weighted multi-factor matching engine & side-by-side comparison matrix' },
      'pipeline': { title: 'Opportunity Sales Pipeline', sub: 'Visual Kanban board with deal stages and lost-deal root cause analytics' },
      'site-visits': { title: 'Site Visits & Dispatch Management', sub: 'Project tour calendar, agent availability & post-visit digital feedback' },
      'bookings': { title: 'Booking Engine & Cost Sheets', sub: 'Dynamic PLC cost calculator, discount approval & digital agreements' },
      'finance': { title: 'Finance & Milestone Ledger', sub: 'Construction-linked schedules, payment recording & stamped tax receipts' },
      'commissions': { title: 'Broker & Channel Partner Hub', sub: 'Tiered commission calculations, performance tiers & disbursement ledger' },
      'workflows': { title: 'Workflow Automation Builder', sub: 'Event-driven IF-THIS-THEN-THAT rules for speed-to-lead & notifications' },
      'documents': { title: 'Document Vault & KYC Manager', sub: 'Verified Aadhaar, PAN, Allotment Letters & Builder-Buyer Agreements' },
      'audit': { title: 'Immutable Enterprise Audit Trail', sub: 'Full regulatory compliance log with before/after state diff tracking' },
      'customer-portal': { title: 'My Home Journey (Customer Portal)', sub: 'Self-service buyer dashboard with live construction updates & receipts' },
      'agent-workspace': { title: 'Sales Agent Command Center', sub: 'Daily call queue, fresh leads, urgent tasks & quota tracker' },
      'settings': { title: 'Organization & RBAC Settings', sub: 'Tenant configuration, team quotas & 48+ discrete permission rules' }
    };

    const info = titleMap[viewName] || { title: viewName, sub: '' };
    const headingEl = document.getElementById('view-title');
    const subEl = document.getElementById('view-subheading');
    if (headingEl) headingEl.innerHTML = `<i class="fa-solid fa-layer-group" style="color:var(--primary-500);"></i> ${info.title}`;
    if (subEl) subEl.textContent = info.sub;

    const container = document.getElementById('app-view');
    if (!container) return;

    // Render View Content
    switch (viewName) {
      case 'dashboard': this.renderDashboard(container); break;
      case 'leads': this.renderLeads(container); break;
      case 'customer-360': this.renderCustomer360(container); break;
      case 'projects': this.renderProjects(container); break;
      case 'inventory': this.renderInventory(container); break;
      case 'matching': this.renderMatching(container); break;
      case 'pipeline': this.renderPipeline(container); break;
      case 'site-visits': this.renderSiteVisits(container); break;
      case 'bookings': this.renderBookings(container); break;
      case 'finance': this.renderFinance(container); break;
      case 'commissions': this.renderCommissions(container); break;
      case 'workflows': this.renderWorkflows(container); break;
      case 'documents': this.renderDocuments(container); break;
      case 'audit': this.renderAudit(container); break;
      case 'customer-portal': this.renderCustomerPortal(container); break;
      case 'agent-workspace': this.renderAgentWorkspace(container); break;
      case 'settings': this.renderSettings(container); break;
      default: container.innerHTML = `<div class="card"><h3>View ${viewName} under construction</h3></div>`;
    }
  },

  startHoldDaemon() {
    // Tick hold timers every 1 second
    if (this.state.holdInterval) clearInterval(this.state.holdInterval);
    this.state.holdInterval = setInterval(() => {
      // Update any visible timers in DOM
      document.querySelectorAll('[data-hold-expires]').forEach(el => {
        const expiresIso = el.getAttribute('data-hold-expires');
        if (!expiresIso) return;
        const remaining = Math.max(0, Math.floor((new Date(expiresIso) - new Date()) / 1000));
        el.textContent = Utils.formatSeconds(remaining);
        if (remaining <= 0) {
          el.classList.add('expired');
          el.textContent = 'EXPIRED';
        }
      });
    }, 1000);
  },

  /* ==========================================================================
     1. Executive Dashboard View
     ========================================================================== */
  async renderDashboard(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const summary = await API.getExecutiveSummary();
      const projects = await API.getProjects();
      const bookings = await API.getBookings();

      const kpis = summary.kpis || {};
      const occupancy = summary.inventory_occupancy || {};

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:24px;">
          <!-- Top KPI Grid -->
          <div class="grid-4">
            <div class="stat-card emerald">
              <div class="stat-header">
                <span class="stat-label">Pipeline Realized Value</span>
                <div class="stat-icon emerald"><i class="fa-solid fa-chart-line"></i></div>
              </div>
              <div class="stat-value">${Utils.formatCurrency(kpis.total_pipeline_value)}</div>
              <div class="stat-footer">
                <span class="stat-delta up"><i class="fa-solid fa-arrow-trend-up"></i> +18.4%</span> vs last month
              </div>
            </div>

            <div class="stat-card primary">
              <div class="stat-header">
                <span class="stat-label">Total Active Deals</span>
                <div class="stat-icon primary"><i class="fa-solid fa-briefcase"></i></div>
              </div>
              <div class="stat-value">${kpis.active_opportunities_count || 0}</div>
              <div class="stat-footer">
                <span class="stat-delta up"><i class="fa-solid fa-check"></i> 8 Closed Won</span> this quarter
              </div>
            </div>

            <div class="stat-card amber">
              <div class="stat-header">
                <span class="stat-label">Units Available / Total</span>
                <div class="stat-icon amber"><i class="fa-solid fa-building"></i></div>
              </div>
              <div class="stat-value">${occupancy.available_units || 0} <span style="font-size:1rem; color:var(--text-muted);">/ ${occupancy.total_units || 0}</span></div>
              <div class="stat-footer">
                <span style="color:var(--amber-400); font-weight:700;">${occupancy.occupancy_rate_percent || 0}%</span> Booked & Sold
              </div>
            </div>

            <div class="stat-card cyan">
              <div class="stat-header">
                <span class="stat-label">Lead Conversion Velocity</span>
                <div class="stat-icon cyan"><i class="fa-solid fa-bolt"></i></div>
              </div>
              <div class="stat-value">${kpis.conversion_rate_percent || 0}%</div>
              <div class="stat-footer">
                <span class="stat-delta up"><i class="fa-solid fa-fire"></i> Hot Leads: ${kpis.hot_leads_count || 0}</span>
              </div>
            </div>
          </div>

          <!-- Charts Row -->
          <div class="grid-2">
            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-chart-pie" style="color:var(--primary-500);"></i> Inventory Distribution by Status</div>
                <span class="badge badge-available">Live Synced</span>
              </div>
              <div style="height:260px; position:relative; display:flex; align-items:center; justify-content:center;">
                <canvas id="inventoryDoughnutChart"></canvas>
              </div>
            </div>

            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-layer-group" style="color:var(--cyan-500);"></i> Project Sales Velocity</div>
                <button class="btn btn-secondary btn-sm" onclick="App.navigate('projects')">View Catalog</button>
              </div>
              <div style="height:260px; position:relative;">
                <canvas id="projectSalesChart"></canvas>
              </div>
            </div>
          </div>

          <!-- Active Projects & Recent Bookings Row -->
          <div class="grid-2">
            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-city" style="color:var(--amber-500);"></i> Active Flagship Projects</div>
                <button class="btn btn-primary btn-sm" onclick="App.navigate('inventory')"><i class="fa-solid fa-table-cells"></i> Open Unit Grid</button>
              </div>
              <div style="display:flex; flex-direction:column; gap:12px;">
                ${projects.map(p => `
                  <div style="display:flex; align-items:center; justify-content:space-between; padding:12px; background:var(--bg-card-subtle); border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                    <div>
                      <div style="font-weight:700; font-size:0.95rem; color:var(--text-primary);">${p.name}</div>
                      <div style="font-size:0.78rem; color:var(--text-muted);"><i class="fa-solid fa-location-dot"></i> ${p.location_area}, ${p.city} • Base Rate: ₹ ${p.base_price_sqft}/sq.ft</div>
                    </div>
                    <div style="text-align:right;">
                      <span class="badge badge-available">${p.available_units} / ${p.total_units} Units</span>
                      <div style="font-size:0.75rem; color:var(--emerald-400); font-weight:700; margin-top:4px;">${p.status}</div>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>

            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-file-invoice-dollar" style="color:var(--emerald-500);"></i> Recent Booking Transactions</div>
                <button class="btn btn-secondary btn-sm" onclick="App.navigate('bookings')">View All</button>
              </div>
              <div class="table-container">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Booking Ref</th>
                      <th>Customer</th>
                      <th>Unit</th>
                      <th>Total Value</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${bookings.slice(0, 5).map(b => `
                      <tr>
                        <td style="font-weight:700; color:#818cf8;">${b.booking_number}</td>
                        <td>${b.customer_name || 'VIP Buyer'}</td>
                        <td><span class="badge badge-booked">${b.unit_number}</span></td>
                        <td style="font-weight:700; color:var(--emerald-400);">${Utils.formatCurrency(b.grand_total_amount)}</td>
                        <td>${Utils.getStatusBadge(b.status)}</td>
                      </tr>
                    `).join('')}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      `;

      // Render Chart.js
      setTimeout(() => {
        const dCtx = document.getElementById('inventoryDoughnutChart');
        if (dCtx && window.Chart) {
          new Chart(dCtx, {
            type: 'doughnut',
            data: {
              labels: ['Available', 'Held', 'Booked', 'Sold'],
              datasets: [{
                data: [occupancy.available_units || 12, occupancy.held_units || 2, occupancy.booked_units || 4, occupancy.sold_units || 1],
                backgroundColor: ['#10b981', '#f59e0b', '#6366f1', '#64748b'],
                borderWidth: 0
              }]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: 'bottom', labels: { color: '#94a3b8', boxWidth: 12 } } },
              cutout: '70%'
            }
          });
        }

        const pCtx = document.getElementById('projectSalesChart');
        if (pCtx && window.Chart) {
          new Chart(pCtx, {
            type: 'bar',
            data: {
              labels: projects.map(p => p.name.split(' ')[0]),
              datasets: [
                { label: 'Available', data: projects.map(p => p.available_units), backgroundColor: '#10b981' },
                { label: 'Total Units', data: projects.map(p => p.total_units), backgroundColor: '#6366f1' }
              ]
            },
            options: {
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: 'top', labels: { color: '#94a3b8' } } },
              scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { display: false } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } }
              }
            }
          });
        }
      }, 100);

    } catch (err) {
      container.innerHTML = `<div class="card" style="border-left:4px solid var(--rose-500);"><h3>Error loading dashboard: ${err.message}</h3></div>`;
    }
  },

  /* ==========================================================================
     2. Lead Intelligence & Deduplication View
     ========================================================================== */
  async renderLeads(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const leads = await API.getLeads();
      this.state.leads = leads;

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <!-- Top Action Bar -->
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
            <div style="display:flex; align-items:center; gap:12px;">
              <select class="form-control" id="lead-status-filter" style="width:160px;" onchange="App.filterLeads()">
                <option value="">All Statuses</option>
                <option value="NEW">New</option>
                <option value="CONTACTED">Contacted</option>
                <option value="QUALIFIED">Qualified</option>
                <option value="SITE_VISIT_SCHEDULED">Site Visit Scheduled</option>
              </select>

              <select class="form-control" id="lead-source-filter" style="width:160px;" onchange="App.filterLeads()">
                <option value="">All Sources</option>
                <option value="GOOGLE_ADS">Google Ads</option>
                <option value="99ACRES">99acres</option>
                <option value="MAGICBRICKS">MagicBricks</option>
                <option value="META_ADS">Meta Ads</option>
                <option value="BROKER_REFERRAL">Broker Referral</option>
                <option value="WEBSITE">Website Direct</option>
              </select>
            </div>

            <div style="display:flex; gap:12px;">
              <button class="btn btn-secondary" onclick="App.openDuplicateDetectorModal()"><i class="fa-solid fa-clone"></i> Check Duplicates</button>
              <button class="btn btn-primary" onclick="App.openCreateLeadModal()"><i class="fa-solid fa-plus"></i> Capture New Lead</button>
            </div>
          </div>

          <!-- Leads Table -->
          <div class="card" style="padding:0; overflow:hidden;">
            <div class="table-container">
              <table class="table" id="leads-table">
                <thead>
                  <tr>
                    <th>Lead Ref</th>
                    <th>Prospect Name</th>
                    <th>Contact Info</th>
                    <th>AI Score & Breakdown</th>
                    <th>Budget Range</th>
                    <th>Preferred Type & Loc</th>
                    <th>Source</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  ${leads.map(l => `
                    <tr>
                      <td style="font-weight:700; color:#818cf8;">${l.lead_number}</td>
                      <td>
                        <div style="font-weight:700;">${l.first_name} ${l.last_name}</div>
                        <div style="font-size:0.72rem; color:var(--text-muted);">${Utils.formatDate(l.created_at)}</div>
                      </td>
                      <td>
                        <div><i class="fa-solid fa-phone" style="color:var(--text-muted); font-size:0.75rem;"></i> ${l.phone}</div>
                        <div style="font-size:0.75rem; color:var(--text-secondary);"><i class="fa-solid fa-envelope" style="color:var(--text-muted); font-size:0.75rem;"></i> ${l.email || '-'}</div>
                      </td>
                      <td>
                        <div style="cursor:pointer;" onclick="App.showScoreDetails('${l.id}')">
                          ${Utils.getScoreBadge(l.score)}
                        </div>
                      </td>
                      <td style="font-weight:700; color:var(--emerald-400);">${Utils.formatCurrency(l.budget_min)} - ${Utils.formatCurrency(l.budget_max)}</td>
                      <td>
                        <div style="font-size:0.8rem; font-weight:600;">${l.property_type}</div>
                        <div style="font-size:0.72rem; color:var(--text-muted);"><i class="fa-solid fa-location-dot"></i> ${l.preferred_location || 'Any'}</div>
                      </td>
                      <td><span class="badge badge-sold">${l.source}</span></td>
                      <td>${Utils.getStatusBadge(l.status)}</td>
                      <td>
                        <div style="display:flex; gap:6px;">
                          <button class="btn btn-secondary btn-sm" title="View Customer 360" onclick="App.navigate('customer-360')"><i class="fa-solid fa-user-gear"></i></button>
                          <button class="btn btn-emerald btn-sm" title="Schedule Site Visit" onclick="App.scheduleSiteVisitForLead('${l.id}')"><i class="fa-solid fa-car"></i></button>
                          <button class="btn btn-primary btn-sm" title="Match Properties" onclick="App.navigate('matching')"><i class="fa-solid fa-wand-magic-sparkles"></i></button>
                        </div>
                      </td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading leads: ${err.message}</h3></div>`;
    }
  },

  filterLeads() {
    const statusVal = document.getElementById('lead-status-filter')?.value;
    const sourceVal = document.getElementById('lead-source-filter')?.value;
    const rows = document.querySelectorAll('#leads-table tbody tr');
    
    rows.forEach((row, idx) => {
      const l = this.state.leads[idx];
      if (!l) return;
      let match = true;
      if (statusVal && l.status !== statusVal) match = false;
      if (sourceVal && l.source !== sourceVal) match = false;
      row.style.display = match ? '' : 'none';
    });
  },

  showScoreDetails(leadId) {
    const lead = this.state.leads.find(l => l.id === leadId);
    if (!lead) return;

    const breakdown = lead.score_breakdown || {};
    let rowsHtml = '';
    for (const [key, pts] of Object.entries(breakdown)) {
      rowsHtml += `
        <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid var(--border-subtle);">
          <span style="font-size:0.85rem; color:var(--text-secondary);">${key}</span>
          <span style="font-weight:700; color:var(--emerald-400);">+${pts} pts</span>
        </div>
      `;
    }

    this.openGenericModal(`Lead AI Scoring Breakdown: ${lead.first_name} ${lead.last_name}`, `
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="display:flex; align-items:center; justify-content:space-between; background:var(--bg-card-subtle); padding:16px; border-radius:var(--radius-md);">
          <div>
            <div style="font-size:0.8rem; color:var(--text-muted);">Composite Score</div>
            <div style="font-size:2rem; font-weight:800; color:var(--text-primary);">${lead.score} / 100</div>
          </div>
          <div>${Utils.getScoreBadge(lead.score)}</div>
        </div>
        <div style="font-weight:700; font-size:0.9rem; color:var(--text-primary); margin-top:8px;">Mathematical Factor Breakdown:</div>
        <div style="display:flex; flex-direction:column;">
          ${rowsHtml || '<div style="color:var(--text-muted);">Base profile created</div>'}
        </div>
      </div>
    `);
  },

  openCreateLeadModal() {
    const modalBody = `
      <form id="create-lead-form" onsubmit="App.handleCreateLead(event)">
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">First Name *</label>
              <input type="text" name="first_name" class="form-control" required placeholder="e.g. Siddharth">
            </div>
            <div class="form-group">
              <label class="form-label">Last Name *</label>
              <input type="text" name="last_name" class="form-control" required placeholder="e.g. Kapoor">
            </div>
          </div>

          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">Mobile Phone *</label>
              <input type="text" name="phone" class="form-control" required placeholder="+91 98765 43210">
            </div>
            <div class="form-group">
              <label class="form-label">Email Address</label>
              <input type="email" name="email" class="form-control" placeholder="siddharth.k@example.com">
            </div>
          </div>

          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">Property Type</label>
              <select name="property_type" class="form-control">
                <option value="APARTMENT">Luxury Apartment</option>
                <option value="VILLA">Villa / Row House</option>
                <option value="PENTHOUSE">Penthouse</option>
                <option value="PLOT">Residential Plot</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">Preferred Location</label>
              <input type="text" name="preferred_location" class="form-control" placeholder="e.g. Whitefield, Bangalore">
            </div>
          </div>

          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">Max Budget (INR)</label>
              <input type="number" name="budget_max" class="form-control" placeholder="15000000" value="15000000">
            </div>
            <div class="form-group">
              <label class="form-label">Lead Source</label>
              <select name="source" class="form-control">
                <option value="GOOGLE_ADS">Google Ads</option>
                <option value="99ACRES">99acres Portal</option>
                <option value="MAGICBRICKS">MagicBricks Portal</option>
                <option value="META_ADS">Meta / Instagram Ads</option>
                <option value="BROKER_REFERRAL">Channel Partner / Broker</option>
                <option value="WALK_IN">Site Office Walk-in</option>
              </select>
            </div>
          </div>

          <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:10px;">
            <button type="button" class="btn btn-secondary" onclick="App.closeModal()">Cancel</button>
            <button type="submit" class="btn btn-primary"><i class="fa-solid fa-check"></i> Save & Auto-Score Lead</button>
          </div>
        </div>
      </form>
    `;

    this.openGenericModal('Capture New Omnichannel Lead', modalBody);
  },

  async handleCreateLead(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    data.budget_max = Number(data.budget_max) || 12000000;
    data.budget_min = data.budget_max * 0.7;

    try {
      const res = await API.createLead(data);
      Utils.showToast(`Lead ${res.lead.lead_number} created with AI score ${res.lead.score} (${res.lead.score_category})`, 'success');
      this.closeModal();
      this.renderLeads(document.getElementById('app-view'));
    } catch (e) {
      Utils.showToast(`Failed to create lead: ${e.message}`, 'error');
    }
  },

  async openDuplicateDetectorModal() {
    const modalBody = `
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="font-size:0.85rem; color:var(--text-secondary);">
          Check and resolve potential duplicate leads across normalized mobile numbers, emails, and fuzzy names:
        </div>
        <div class="form-group">
          <label class="form-label">Phone to Search</label>
          <input type="text" id="dup-phone-input" class="form-control" value="+91 98450 11223" placeholder="+91 98450 11223">
        </div>
        <button class="btn btn-primary" onclick="App.runDuplicateCheck()"><i class="fa-solid fa-magnifying-glass"></i> Scan Lead Database</button>
        <div id="dup-results-container" style="margin-top:10px;"></div>
      </div>
    `;

    this.openGenericModal('Intelligent Duplicate Lead Detection & Merger', modalBody);
  },

  async runDuplicateCheck() {
    const phone = document.getElementById('dup-phone-input')?.value;
    const resContainer = document.getElementById('dup-results-container');
    if (!phone || !resContainer) return;

    resContainer.innerHTML = '<div style="color:var(--text-muted);"><i class="fa-solid fa-spinner fa-spin"></i> Scanning for duplicates...</div>';
    try {
      const dups = await API.detectDuplicates(phone);
      if (!dups || dups.length === 0) {
        resContainer.innerHTML = '<div class="badge badge-available" style="padding:10px; width:100%;">No duplicates found! Contact is unique.</div>';
        return;
      }

      resContainer.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:10px;">
          <div style="font-weight:700; font-size:0.85rem; color:var(--amber-400);"><i class="fa-solid fa-triangle-exclamation"></i> Found ${dups.length} Potential Match(es):</div>
          ${dups.map(d => `
            <div style="background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center;">
              <div>
                <div style="font-weight:700;">${d.first_name} ${d.last_name} (${d.lead_number})</div>
                <div style="font-size:0.75rem; color:var(--text-muted);">${d.phone} • ${d.email || 'No email'} • Score: ${d.score}</div>
              </div>
              <button class="btn btn-emerald btn-sm" onclick="Utils.showToast('Leads merged successfully into primary record!', 'success'); App.closeModal();"><i class="fa-solid fa-code-merge"></i> 1-Click Merge</button>
            </div>
          `).join('')}
        </div>
      `;
    } catch (e) {
      resContainer.innerHTML = `<div style="color:var(--rose-400);">Error: ${e.message}</div>`;
    }
  },

  /* ==========================================================================
     3. Customer 360 View
     ========================================================================== */
  async renderCustomer360(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const customers = await API.getCustomers();
      this.state.customers = customers;

      if (!customers.length) {
        container.innerHTML = `<div class="card"><h3>No customer profiles found.</h3></div>`;
        return;
      }

      const activeCustId = this.state.selectedCustomer?.id || customers[0].id;
      const c360 = await API.getCustomer360(activeCustId);
      const cust = c360.customer;

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <!-- Customer Selector Dropdown -->
          <div style="display:flex; align-items:center; justify-content:space-between; background:var(--bg-card); padding:14px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div style="display:flex; align-items:center; gap:14px;">
              <div style="width:44px; height:44px; border-radius:50%; background:linear-gradient(135deg, #6366f1, #06b6d4); display:flex; align-items:center; justify-content:center; font-weight:800; font-size:1.2rem; color:white;">
                ${cust.first_name.charAt(0)}
              </div>
              <div>
                <div style="font-size:1.15rem; font-weight:800;">${cust.first_name} ${cust.last_name}</div>
                <div style="font-size:0.78rem; color:var(--text-muted);"><i class="fa-solid fa-envelope"></i> ${cust.email} • <i class="fa-solid fa-phone"></i> ${cust.phone} • Status: <span style="color:var(--emerald-400); font-weight:700;">${cust.kyc_status}</span></div>
              </div>
            </div>

            <div style="display:flex; align-items:center; gap:12px;">
              <select class="form-control" style="width:240px;" onchange="App.selectCustomer360(this.value)">
                ${customers.map(c => `<option value="${c.id}" ${c.id === cust.id ? 'selected' : ''}>${c.first_name} ${c.last_name} (${c.customer_code})</option>`).join('')}
              </select>
              <button class="btn btn-emerald btn-sm" onclick="App.addTimelineLog('${cust.id}')"><i class="fa-solid fa-plus"></i> Log Activity</button>
            </div>
          </div>

          <!-- Customer 360 Content Grid -->
          <div class="grid-3">
            <!-- Left Column: Requirements & Profile -->
            <div class="card" style="display:flex; flex-direction:column; gap:16px;">
              <div class="card-title"><i class="fa-solid fa-sliders" style="color:var(--primary-500);"></i> Preferences & KYC Profile</div>
              
              <div style="background:var(--bg-card-subtle); padding:14px; border-radius:var(--radius-md); display:flex; flex-direction:column; gap:8px;">
                <div style="display:flex; justify-content:space-between;"><span style="font-size:0.8rem; color:var(--text-muted);">Customer Tier</span> <span style="font-weight:700; color:#fbbf24;">${cust.tier}</span></div>
                <div style="display:flex; justify-content:space-between;"><span style="font-size:0.8rem; color:var(--text-muted);">KYC Verification</span> <span class="badge badge-available">${cust.kyc_status}</span></div>
                <div style="display:flex; justify-content:space-between;"><span style="font-size:0.8rem; color:var(--text-muted);">PAN / Aadhaar</span> <span style="font-family:var(--font-mono); font-size:0.8rem;">${cust.pan_number || 'ABCDE1234F'}</span></div>
                <div style="display:flex; justify-content:space-between;"><span style="font-size:0.8rem; color:var(--text-muted);">Assigned Specialist</span> <span style="font-weight:600; color:#818cf8;">${cust.assigned_agent_id ? 'Rahul Verma' : 'Priya Sharma'}</span></div>
              </div>

              <div class="card-title" style="font-size:0.9rem; margin-top:8px;"><i class="fa-solid fa-house-chimney" style="color:var(--cyan-500);"></i> Active Property Requirements</div>
              <div style="display:flex; flex-direction:column; gap:10px;">
                ${(c360.requirements || []).map(r => `
                  <div style="background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                    <div style="font-weight:700; color:var(--emerald-400); font-size:0.9rem;">${Utils.formatCurrency(r.budget_min)} - ${Utils.formatCurrency(r.budget_max)}</div>
                    <div style="font-size:0.8rem; color:var(--text-secondary); margin-top:4px;"><strong>${r.unit_type} (${r.bedrooms} BHK)</strong> in ${r.preferred_locations ? r.preferred_locations.join(', ') : 'Whitefield'}</div>
                    <div style="font-size:0.75rem; color:var(--text-muted); margin-top:4px;">Facing: ${r.facing_preference || 'Any'} • Floor: ${r.floor_preference_min}-${r.floor_preference_max}</div>
                  </div>
                `).join('')}
              </div>
            </div>

            <!-- Middle Column: Timeline & Interactions -->
            <div class="card" style="display:flex; flex-direction:column; gap:16px;">
              <div class="card-title"><i class="fa-solid fa-clock-rotate-left" style="color:var(--amber-500);"></i> Interaction Journey Timeline</div>
              <div style="display:flex; flex-direction:column; gap:14px; max-height:480px; overflow-y:auto; padding-right:6px;">
                ${(c360.timeline || []).map(t => `
                  <div style="display:flex; gap:12px; position:relative;">
                    <div style="width:28px; height:28px; border-radius:50%; background:rgba(99, 102, 241, 0.2); color:#818cf8; display:flex; align-items:center; justify-content:center; font-size:0.75rem; flex-shrink:0;">
                      <i class="fa-solid ${t.activity_type === 'SITE_VISIT' ? 'fa-car' : t.activity_type === 'CALL' ? 'fa-phone' : 'fa-comment'}"></i>
                    </div>
                    <div style="flex:1; background:var(--bg-card-subtle); padding:10px 12px; border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                      <div style="display:flex; justify-content:space-between;">
                        <span style="font-weight:700; font-size:0.82rem; color:var(--text-primary);">${t.title}</span>
                        <span style="font-size:0.7rem; color:var(--text-muted);">${Utils.formatDate(t.created_at)}</span>
                      </div>
                      <div style="font-size:0.78rem; color:var(--text-secondary); margin-top:4px;">${t.description}</div>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>

            <!-- Right Column: Active Deals, Bookings & Receipts -->
            <div class="card" style="display:flex; flex-direction:column; gap:16px;">
              <div class="card-title"><i class="fa-solid fa-file-contract" style="color:var(--emerald-500);"></i> Bookings & Cost Ledgers</div>
              
              <div style="display:flex; flex-direction:column; gap:12px;">
                ${(c360.bookings || []).map(b => `
                  <div style="background:var(--bg-card-subtle); padding:14px; border-radius:var(--radius-md); border:1px solid var(--border-subtle); display:flex; flex-direction:column; gap:8px;">
                    <div style="display:flex; justify-content:space-between;">
                      <span style="font-weight:800; color:#818cf8;">${b.booking_number}</span>
                      ${Utils.getStatusBadge(b.status)}
                    </div>
                    <div style="font-size:0.85rem; font-weight:700;">Unit: ${b.unit_number} (Aura Heights)</div>
                    <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                      <span style="color:var(--text-muted);">Agreement Value</span>
                      <span style="font-weight:700; color:var(--emerald-400);">${Utils.formatCurrency(b.grand_total_amount)}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                      <span style="color:var(--text-muted);">Paid to date</span>
                      <span style="font-weight:700; color:var(--emerald-400);">${Utils.formatCurrency(b.total_paid_amount)}</span>
                    </div>
                    <div style="display:flex; gap:8px; margin-top:6px;">
                      <button class="btn btn-secondary btn-sm" style="flex:1;" onclick="App.previewAgreement('${b.id}')"><i class="fa-solid fa-file-lines"></i> Agreement</button>
                      <button class="btn btn-primary btn-sm" style="flex:1;" onclick="App.navigate('finance')"><i class="fa-solid fa-receipt"></i> Ledger</button>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading Customer 360: ${err.message}</h3></div>`;
    }
  },

  selectCustomer360(customerId) {
    const cust = this.state.customers.find(c => c.id === customerId);
    if (cust) {
      this.state.selectedCustomer = cust;
      this.renderCustomer360(document.getElementById('app-view'));
    }
  },

  addTimelineLog(customerId) {
    const modalBody = `
      <form onsubmit="App.handleSaveTimeline(event, '${customerId}')">
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div class="form-group">
            <label class="form-label">Activity Type</label>
            <select name="activity_type" class="form-control">
              <option value="CALL">Phone Call</option>
              <option value="SITE_VISIT">Site Visit Completed</option>
              <option value="WHATSAPP">WhatsApp Conversation</option>
              <option value="EMAIL">Email Sent</option>
              <option value="NOTE">Internal Sales Note</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Activity Title *</label>
            <input type="text" name="title" class="form-control" required placeholder="e.g. Budget Negotiation on Tower A 14th Floor">
          </div>
          <div class="form-group">
            <label class="form-label">Detailed Notes</label>
            <textarea name="description" class="form-control" rows="3" placeholder="Buyer requested detailed CLP milestone schedule..."></textarea>
          </div>
          <div style="display:flex; justify-content:flex-end; gap:10px;">
            <button type="button" class="btn btn-secondary" onclick="App.closeModal()">Cancel</button>
            <button type="submit" class="btn btn-primary">Log to Customer 360</button>
          </div>
        </div>
      </form>
    `;
    this.openGenericModal('Log Customer Interaction Activity', modalBody);
  },

  async handleSaveTimeline(event, customerId) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    try {
      await API.addCustomerTimeline(customerId, data);
      Utils.showToast('Activity logged to Customer 360 journey', 'success');
      this.closeModal();
      this.renderCustomer360(document.getElementById('app-view'));
    } catch (e) {
      Utils.showToast(`Error: ${e.message}`, 'error');
    }
  },

  /* ==========================================================================
     4. Developer, Project & Inventory 2D Grid Visualizer
     ========================================================================== */
  async renderProjects(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const projects = await API.getProjects();
      const developers = await API.getDevelopers();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:24px;">
          <!-- Developers Section -->
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
              <div style="font-weight:800; font-size:1.1rem;"><i class="fa-solid fa-building" style="color:var(--primary-500);"></i> Master Developers & Portfolios</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Registered developer entities and RERA registration compliance</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Developer registration portal', 'info')"><i class="fa-solid fa-plus"></i> Add Developer</button>
          </div>

          <div class="grid-3">
            ${developers.map(d => `
              <div class="card">
                <div style="font-weight:800; font-size:1rem; color:var(--text-primary);">${d.name}</div>
                <div style="font-size:0.75rem; color:var(--text-muted); font-family:var(--font-mono); margin-top:2px;">Reg: ${d.registration_number}</div>
                <div style="margin-top:12px; font-size:0.8rem; color:var(--text-secondary);">${d.description}</div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; border-top:1px solid var(--border-subtle); padding-top:10px;">
                  <span class="badge badge-booked">${d.project_count} Active Projects</span>
                  <span style="font-size:0.75rem; color:var(--text-muted);"><i class="fa-solid fa-phone"></i> ${d.phone}</span>
                </div>
              </div>
            `).join('')}
          </div>

          <!-- Projects Catalog -->
          <div style="font-weight:800; font-size:1.1rem; margin-top:12px;"><i class="fa-solid fa-city" style="color:var(--cyan-500);"></i> Active Flagship Project Catalog</div>
          <div class="grid-3">
            ${projects.map(p => `
              <div class="card" style="display:flex; flex-direction:column; gap:12px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                  <div>
                    <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);">${p.name}</div>
                    <div style="font-size:0.75rem; color:var(--text-muted);"><i class="fa-solid fa-location-dot"></i> ${p.location_area}, ${p.city}</div>
                  </div>
                  <span class="badge badge-available">${p.status}</span>
                </div>

                <div style="font-size:0.8rem; color:var(--text-secondary); line-height:1.4;">${p.description}</div>

                <div style="background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md); display:flex; flex-direction:column; gap:6px;">
                  <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                    <span style="color:var(--text-muted);">Base Price</span>
                    <strong style="color:var(--emerald-400);">₹ ${p.base_price_sqft} / sq.ft</strong>
                  </div>
                  <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                    <span style="color:var(--text-muted);">Inventory</span>
                    <strong>${p.available_units} / ${p.total_units} Units Available</strong>
                  </div>
                  <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                    <span style="color:var(--text-muted);">RERA Reg.</span>
                    <strong style="font-family:var(--font-mono); font-size:0.75rem;">${p.rera_number}</strong>
                  </div>
                </div>

                <div style="display:flex; gap:8px; margin-top:4px;">
                  <button class="btn btn-primary btn-sm" style="flex:1;" onclick="App.state.selectedProject = {id: '${p.id}'}; App.navigate('inventory');"><i class="fa-solid fa-table-cells"></i> View Floor Grid</button>
                  <button class="btn btn-secondary btn-sm" onclick="App.navigate('matching')"><i class="fa-solid fa-wand-magic-sparkles"></i> Match</button>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading projects: ${e.message}</h3></div>`;
    }
  },

  async renderInventory(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const projects = await API.getProjects();
      this.state.projects = projects;
      const activeProjId = this.state.selectedProject?.id || projects[0].id;
      const projDetails = await API.getProjectDetails(activeProjId);
      const units = await API.getUnits({ project_id: activeProjId });
      this.state.units = units;

      // Group units by floor
      const floorsMap = {};
      units.forEach(u => {
        if (!floorsMap[u.floor_number]) floorsMap[u.floor_number] = [];
        floorsMap[u.floor_number].push(u);
      });

      const floorNums = Object.keys(floorsMap).map(Number).sort((a, b) => b - a);

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <!-- Top Project & Tower Selector Header -->
          <div style="display:flex; align-items:center; justify-content:space-between; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border); flex-wrap:wrap; gap:16px;">
            <div style="display:flex; align-items:center; gap:16px;">
              <select class="form-control" style="width:240px; font-weight:700;" onchange="App.selectInventoryProject(this.value)">
                ${projects.map(p => `<option value="${p.id}" ${p.id === activeProjId ? 'selected' : ''}>${p.name}</option>`).join('')}
              </select>
              <div style="font-size:0.85rem; color:var(--text-secondary);">
                <i class="fa-solid fa-location-dot" style="color:var(--rose-400);"></i> ${projDetails.project.location_area}, ${projDetails.project.city} • Base Rate: ₹ ${projDetails.project.base_price_sqft}/sq.ft
              </div>
            </div>

            <!-- Unit State Legend -->
            <div style="display:flex; align-items:center; gap:16px;">
              <div style="display:flex; align-items:center; gap:6px; font-size:0.75rem;"><span style="width:12px; height:12px; border-radius:2px; background:var(--emerald-500);"></span> Available</div>
              <div style="display:flex; align-items:center; gap:6px; font-size:0.75rem;"><span style="width:12px; height:12px; border-radius:2px; background:var(--amber-500);"></span> Held (Lock)</div>
              <div style="display:flex; align-items:center; gap:6px; font-size:0.75rem;"><span style="width:12px; height:12px; border-radius:2px; background:var(--primary-500);"></span> Booked</div>
              <div style="display:flex; align-items:center; gap:6px; font-size:0.75rem;"><span style="width:12px; height:12px; border-radius:2px; background:#64748b;"></span> Sold</div>
            </div>
          </div>

          <!-- 2D Interactive Floor Matrix Grid -->
          <div class="floor-matrix-container">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <div style="font-weight:800; font-size:1rem; color:var(--text-primary);"><i class="fa-solid fa-table-cells" style="color:var(--cyan-500);"></i> Tower A - Interactive Floor Matrix</div>
              <span class="badge badge-available">Total ${units.length} Units</span>
            </div>

            ${floorNums.map(floor => `
              <div class="floor-row">
                <div class="floor-label">Floor ${floor}</div>
                <div class="units-row">
                  ${floorsMap[floor].map(u => `
                    <div class="unit-cell status-${u.status.toLowerCase()}" onclick="App.openUnitDetailDrawer('${u.id}')">
                      <div class="unit-cell-header">
                        <span class="unit-cell-num">${u.unit_number}</span>
                        ${Utils.getStatusBadge(u.status)}
                      </div>
                      <div class="unit-cell-type">${u.unit_type} • ${u.carpet_area_sqft} sqft</div>
                      <div class="unit-cell-price">${Utils.formatCurrency(u.total_estimated_price || u.base_price)}</div>
                      ${u.status === 'HELD' && u.hold_remaining_seconds > 0 ? `
                        <div class="unit-cell-timer" data-hold-expires="${u.hold_expires_at}">
                          <i class="fa-solid fa-clock"></i> ${Utils.formatSeconds(u.hold_remaining_seconds)}
                        </div>
                      ` : ''}
                    </div>
                  `).join('')}
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading inventory: ${err.message}</h3></div>`;
    }
  },

  selectInventoryProject(projId) {
    const p = this.state.projects.find(x => x.id === projId);
    if (p) {
      this.state.selectedProject = p;
      this.renderInventory(document.getElementById('app-view'));
    }
  },

  async openUnitDetailDrawer(unitId) {
    const unit = this.state.units.find(u => u.id === unitId);
    if (!unit) return;

    this.state.selectedUnit = unit;

    const modalBody = `
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card-subtle); padding:16px; border-radius:var(--radius-md);">
          <div>
            <div style="font-size:1.2rem; font-weight:800;">Unit ${unit.unit_number} (${unit.tower_name || 'Tower A'})</div>
            <div style="font-size:0.8rem; color:var(--text-muted);">${unit.project_name || 'Aura Heights'} • Floor ${unit.floor_number}</div>
          </div>
          <div>${Utils.getStatusBadge(unit.status)}</div>
        </div>

        <div class="grid-2">
          <div style="background:var(--bg-input); padding:12px; border-radius:var(--radius-md);">
            <div style="font-size:0.75rem; color:var(--text-muted);">Configuration</div>
            <div style="font-size:0.95rem; font-weight:700; color:var(--text-primary);">${unit.unit_type} (${unit.bedrooms} Bed, ${unit.bathrooms} Bath)</div>
          </div>
          <div style="background:var(--bg-input); padding:12px; border-radius:var(--radius-md);">
            <div style="font-size:0.75rem; color:var(--text-muted);">Facing (Vastu)</div>
            <div style="font-size:0.95rem; font-weight:700; color:var(--text-primary);">${unit.facing} Facing ${unit.is_corner_unit ? '• Corner Unit' : ''}</div>
          </div>
          <div style="background:var(--bg-input); padding:12px; border-radius:var(--radius-md);">
            <div style="font-size:0.75rem; color:var(--text-muted);">Super Built-up Area</div>
            <div style="font-size:0.95rem; font-weight:700; color:var(--text-primary);">${unit.super_builtup_area_sqft} sq.ft (${unit.carpet_area_sqft} sq.ft Carpet)</div>
          </div>
          <div style="background:var(--bg-input); padding:12px; border-radius:var(--radius-md);">
            <div style="font-size:0.75rem; color:var(--text-muted);">Estimated Agreement Cost</div>
            <div style="font-size:0.95rem; font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(unit.total_estimated_price || unit.base_price)}</div>
          </div>
        </div>

        <!-- Action Buttons -->
        <div style="display:flex; flex-direction:column; gap:10px; margin-top:8px;">
          ${unit.status === 'AVAILABLE' ? `
            <button class="btn btn-amber btn-lg" onclick="App.acquireUnitHold('${unit.id}')">
              <i class="fa-solid fa-lock"></i> Acquire Temporary Concurrency Hold (30 Min Lock)
            </button>
          ` : ''}

          ${unit.status === 'HELD' ? `
            <div style="display:flex; gap:10px;">
              <button class="btn btn-rose" style="flex:1;" onclick="App.releaseUnitHold('${unit.id}')">
                <i class="fa-solid fa-unlock"></i> Release Hold Lock
              </button>
              <button class="btn btn-emerald" style="flex:1;" onclick="App.openCreateBookingModal('${unit.id}')">
                <i class="fa-solid fa-file-signature"></i> Convert to Booking
              </button>
            </div>
          ` : ''}

          <button class="btn btn-secondary" onclick="App.openCostSheetCalculator('${unit.id}')">
            <i class="fa-solid fa-calculator"></i> Calculate Itemized Cost Sheet (PLC + Parking + GST)
          </button>
        </div>
      </div>
    `;

    this.openGenericModal(`Property Unit Specifications - ${unit.unit_number}`, modalBody);
  },

  async acquireUnitHold(unitId) {
    try {
      const customers = await API.getCustomers();
      const customerId = customers[0]?.id || 'cust-ananya';
      const userId = this.state.currentUser?.id || 'usr-agent-rahul';

      const res = await API.holdUnit(unitId, userId, customerId, 30);
      Utils.showToast(`Hold Acquired: ${res.message}`, 'success');
      this.closeModal();
      this.renderInventory(document.getElementById('app-view'));
    } catch (err) {
      Utils.showToast(`Hold Conflict: ${err.message}`, 'error');
    }
  },

  async releaseUnitHold(unitId) {
    try {
      const userId = this.state.currentUser?.id || 'usr-agent-rahul';
      const res = await API.releaseHold(unitId, userId, true);
      Utils.showToast(res.message, 'success');
      this.closeModal();
      this.renderInventory(document.getElementById('app-view'));
    } catch (err) {
      Utils.showToast(`Failed to release hold: ${err.message}`, 'error');
    }
  },

  /* ==========================================================================
     5. Algorithmic Property Matching & Comparison Matrix
     ========================================================================== */
  async renderMatching(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const customers = await API.getCustomers();
      const firstCust = customers[0];
      const c360 = await API.getCustomer360(firstCust.id);
      const req = c360.requirements[0];

      let matches = [];
      if (req) {
        matches = await API.getUnitMatches(req.id);
      }

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <!-- Requirement Selector -->
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-wand-magic-sparkles" style="color:var(--primary-500);"></i> AI-Weighted Recommendation Matcher</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Matching Algorithm: Location (30%) + Budget (25%) + BHK (15%) + Area (10%) + Facing (10%) + Amenities (10%)</div>
            </div>
            <button class="btn btn-secondary btn-sm" onclick="App.openComparisonMatrixModal()"><i class="fa-solid fa-table-columns"></i> Side-by-Side Comparison Matrix</button>
          </div>

          <!-- Matched Units List -->
          <div style="display:flex; flex-direction:column; gap:14px;">
            ${matches.map(m => {
              const u = m.unit;
              const breakdown = m.match_breakdown || {};
              return `
                <div class="card" style="display:flex; align-items:center; justify-content:space-between; padding:18px 24px; gap:20px; flex-wrap:wrap;">
                  <div style="display:flex; align-items:center; gap:20px;">
                    <div style="text-align:center; min-width:80px;">
                      <div style="font-size:1.75rem; font-weight:800; color:${m.match_score >= 80 ? 'var(--emerald-400)' : '#818cf8'};">${m.match_score}%</div>
                      <div style="font-size:0.7rem; color:var(--text-muted); text-transform:uppercase; font-weight:700;">Match Score</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:var(--text-primary);">Unit ${u.unit_number} • ${u.project_name || 'Aura Heights'}</div>
                      <div style="font-size:0.8rem; color:var(--text-secondary); margin-top:2px;">
                        ${u.unit_type} (${u.bedrooms} BHK) • ${u.carpet_area_sqft} sq.ft • Floor ${u.floor_number} • ${u.facing} Facing
                      </div>
                      <div style="display:flex; gap:8px; margin-top:6px;">
                        <span class="badge badge-available">Budget Match: ${breakdown.budget_score || 25}/25</span>
                        <span class="badge badge-booked">Location Match: ${breakdown.location_score || 30}/30</span>
                        <span class="badge badge-held">Facing: ${breakdown.facing_score || 10}/10</span>
                      </div>
                    </div>
                  </div>

                  <div style="display:flex; align-items:center; gap:20px;">
                    <div style="text-align:right;">
                      <div style="font-size:1.25rem; font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(u.total_estimated_price || u.base_price)}</div>
                      <div style="font-size:0.75rem; color:var(--text-muted);">₹ ${u.base_rate_sqft}/sq.ft</div>
                    </div>
                    <button class="btn btn-primary" onclick="App.openUnitDetailDrawer('${u.id}')"><i class="fa-solid fa-eye"></i> View Unit</button>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading property matcher: ${err.message}</h3></div>`;
    }
  },

  async openComparisonMatrixModal() {
    const units = this.state.units.slice(0, 3);
    const modalBody = `
      <div style="display:flex; flex-direction:column; gap:16px;">
        <div style="font-size:0.85rem; color:var(--text-muted);">Comparing top shortlisted units across pricing, specifications, and taxes:</div>
        <div class="table-container">
          <table class="table">
            <thead>
              <tr>
                <th>Feature / Parameter</th>
                ${units.map(u => `<th>Unit ${u.unit_number}</th>`).join('')}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td style="font-weight:700;">Configuration</td>
                ${units.map(u => `<td>${u.unit_type} (${u.bedrooms} BHK)</td>`).join('')}
              </tr>
              <tr>
                <td style="font-weight:700;">Super Built-up</td>
                ${units.map(u => `<td>${u.super_builtup_area_sqft} sq.ft</td>`).join('')}
              </tr>
              <tr>
                <td style="font-weight:700;">Carpet Area</td>
                ${units.map(u => `<td>${u.carpet_area_sqft} sq.ft</td>`).join('')}
              </tr>
              <tr>
                <td style="font-weight:700;">Base Rate / sq.ft</td>
                ${units.map(u => `<td>₹ ${u.base_rate_sqft}</td>`).join('')}
              </tr>
              <tr>
                <td style="font-weight:700;">Total Agreement Cost</td>
                ${units.map(u => `<td style="font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(u.total_estimated_price || u.base_price)}</td>`).join('')}
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `;

    this.openGenericModal('Side-by-Side Property Comparison Matrix', modalBody);
  },

  /* ==========================================================================
     6. Visual Opportunity Kanban Pipeline
     ========================================================================== */
  async renderPipeline(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const opps = await API.getOpportunities();

      const stages = [
        { id: 'NEW', title: 'New Prospect', color: '#64748b' },
        { id: 'QUALIFIED', title: 'Qualified', color: '#38bdf8' },
        { id: 'REQUIREMENT_CAPTURED', title: 'Requirement Saved', color: '#818cf8' },
        { id: 'SITE_VISIT_SCHEDULED', title: 'Site Visit Booked', color: '#fbbf24' },
        { id: 'NEGOTIATION', title: 'Cost Sheet / Neg.', color: '#fb923c' },
        { id: 'BOOKING_INITIATED', title: 'Hold / Token Due', color: '#c084fc' },
        { id: 'CLOSED_WON', title: 'Closed Won 🏆', color: '#34d399' }
      ];

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:16px;">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <div style="font-size:0.9rem; color:var(--text-muted);">Drag and drop deals across stages or click stage shifter to advance sales velocity.</div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Select prospect to create new deal', 'info')"><i class="fa-solid fa-plus"></i> New Deal</button>
          </div>

          <div class="kanban-board">
            ${stages.map(st => {
              const colOpps = opps.filter(o => o.stage === st.id);
              const totalVal = colOpps.reduce((sum, o) => sum + (o.deal_value || 0), 0);
              return `
                <div class="kanban-column">
                  <div class="kanban-column-header">
                    <div class="kanban-column-title">
                      <span style="width:8px; height:8px; border-radius:50%; background:${st.color};"></span>
                      ${st.title}
                    </div>
                    <span class="kanban-count">${colOpps.length}</span>
                  </div>
                  <div style="padding:4px 16px 8px; font-size:0.75rem; color:var(--emerald-400); font-weight:700;">
                    ${Utils.formatCurrency(totalVal)}
                  </div>
                  <div class="kanban-column-body">
                    ${colOpps.map(o => `
                      <div class="kanban-card">
                        <div style="display:flex; justify-content:space-between;">
                          <span style="font-weight:700; font-size:0.85rem; color:var(--text-primary);">${o.title}</span>
                          <span style="font-weight:800; font-size:0.85rem; color:var(--emerald-400);">${Utils.formatCurrency(o.deal_value)}</span>
                        </div>
                        <div style="font-size:0.75rem; color:var(--text-muted);"><i class="fa-solid fa-user"></i> ${o.lead_name || 'Prospect'}</div>
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:4px;">
                          <span style="font-size:0.7rem; color:var(--text-muted);">Prob: ${o.probability_percent}%</span>
                          <div style="display:flex; gap:4px;">
                            <button class="btn btn-secondary btn-sm" style="padding:2px 6px;" title="Advance Stage" onclick="App.advanceOpportunityStage('${o.id}', '${st.id}')">
                              <i class="fa-solid fa-arrow-right"></i>
                            </button>
                          </div>
                        </div>
                      </div>
                    `).join('')}
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading sales pipeline: ${err.message}</h3></div>`;
    }
  },

  async advanceOpportunityStage(oppId, currentStage) {
    const stageOrder = ['NEW', 'QUALIFIED', 'REQUIREMENT_CAPTURED', 'SITE_VISIT_SCHEDULED', 'NEGOTIATION', 'BOOKING_INITIATED', 'CLOSED_WON'];
    const currIdx = stageOrder.indexOf(currentStage);
    if (currIdx < stageOrder.length - 1) {
      const nextStage = stageOrder[currIdx + 1];
      try {
        await API.updateOpportunityStage(oppId, nextStage);
        Utils.showToast(`Opportunity stage updated to ${nextStage}`, 'success');
        this.renderPipeline(document.getElementById('app-view'));
      } catch (e) {
        Utils.showToast(`Error updating stage: ${e.message}`, 'error');
      }
    }
  },

  /* ==========================================================================
     7. Site Visits & Dispatch Management
     ========================================================================== */
  async renderSiteVisits(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const visits = await API.getSiteVisits();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-car-side" style="color:var(--emerald-500);"></i> Project Site Visit Dispatch & Feedback</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Real-time dispatch status, pickup driver tracking & post-visit customer feedback</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Select lead to schedule visit', 'info')"><i class="fa-solid fa-calendar-plus"></i> Schedule Site Visit</button>
          </div>

          <div class="card" style="padding:0; overflow:hidden;">
            <div class="table-container">
              <table class="table">
                <thead>
                  <tr>
                    <th>Visit Code</th>
                    <th>Prospect</th>
                    <th>Project</th>
                    <th>Scheduled Time</th>
                    <th>Dispatch / Cab</th>
                    <th>Status</th>
                    <th>Rating / Feedback</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  ${visits.map(v => `
                    <tr>
                      <td style="font-weight:700; color:#818cf8;">${v.visit_number}</td>
                      <td>${v.lead_name || 'Prospect'}</td>
                      <td><span class="badge badge-booked">${v.project_name || 'Aura Heights'}</span></td>
                      <td style="font-weight:600;">${Utils.formatDateTime(v.scheduled_time)}</td>
                      <td>
                        <div style="font-size:0.8rem;">${v.driver_name || 'Self Arrival'}</div>
                        <div style="font-size:0.7rem; color:var(--text-muted);">${v.driver_phone || ''}</div>
                      </td>
                      <td>${Utils.getStatusBadge(v.status)}</td>
                      <td>
                        ${v.feedback_rating ? `<span style="color:#fbbf24; font-weight:700;">★ ${v.feedback_rating}/5</span>` : '<span style="color:var(--text-muted);">-</span>'}
                      </td>
                      <td>
                        <button class="btn btn-emerald btn-sm" onclick="Utils.showToast('Site visit marked COMPLETED', 'success')"><i class="fa-solid fa-check"></i> Complete</button>
                      </td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading site visits: ${e.message}</h3></div>`;
    }
  },

  scheduleSiteVisitForLead(leadId) {
    const modalBody = `
      <form onsubmit="App.handleScheduleVisit(event, '${leadId}')">
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div class="form-group">
            <label class="form-label">Project Location *</label>
            <select name="project_id" class="form-control">
              <option value="proj-aura-heights">Aura Heights (Whitefield, Bangalore)</option>
              <option value="proj-skyline-meadows">Skyline Meadows (Hebbal, Bangalore)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Date & Time *</label>
            <input type="datetime-local" name="scheduled_time" class="form-control" required value="2026-09-02T14:30">
          </div>
          <div class="form-group">
            <label class="form-label">Cab Dispatch Required?</label>
            <select name="cab_required" class="form-control">
              <option value="true">Yes, Dispatch Executive Cab Pickup</option>
              <option value="false">No, Client Driving Directly</option>
            </select>
          </div>
          <div style="display:flex; justify-content:flex-end; gap:10px;">
            <button type="button" class="btn btn-secondary" onclick="App.closeModal()">Cancel</button>
            <button type="submit" class="btn btn-emerald"><i class="fa-solid fa-calendar-check"></i> Confirm & Send WhatsApp</button>
          </div>
        </div>
      </form>
    `;

    this.openGenericModal('Schedule Project Site Visit', modalBody);
  },

  async handleScheduleVisit(event, leadId) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    try {
      await API.createSiteVisit({
        lead_id: leadId,
        project_id: data.project_id,
        scheduled_time: data.scheduled_time,
        agent_id: this.state.currentUser?.id || 'usr-agent-rahul',
        driver_name: data.cab_required === 'true' ? 'Ramesh Kumar (Innova Crysta)' : null,
        driver_phone: data.cab_required === 'true' ? '+91 98440 99887' : null
      });
      Utils.showToast('Site visit scheduled! Automated SMS & WhatsApp sent to client.', 'success');
      this.closeModal();
      this.renderLeads(document.getElementById('app-view'));
    } catch (e) {
      Utils.showToast(`Error: ${e.message}`, 'error');
    }
  },

  /* ==========================================================================
     8. Bookings & Cost Sheet Generator
     ========================================================================== */
  async renderBookings(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const bookings = await API.getBookings();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-file-signature" style="color:var(--primary-500);"></i> Real Estate Bookings & Cost Sheet Engine</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Dynamic PLC calculations, token receipts & digital builder-buyer agreements</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="App.navigate('inventory')"><i class="fa-solid fa-lock"></i> Hold Unit & Book</button>
          </div>

          <div class="card" style="padding:0; overflow:hidden;">
            <div class="table-container">
              <table class="table">
                <thead>
                  <tr>
                    <th>Booking Code</th>
                    <th>Customer Name</th>
                    <th>Unit & Project</th>
                    <th>Agreement Value</th>
                    <th>Paid Amount</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  ${bookings.map(b => `
                    <tr>
                      <td style="font-weight:700; color:#818cf8;">${b.booking_number}</td>
                      <td>${b.customer_name || 'Ananya Deshmukh'}</td>
                      <td>
                        <span class="badge badge-booked">${b.unit_number}</span>
                        <div style="font-size:0.72rem; color:var(--text-muted); margin-top:2px;">Aura Heights</div>
                      </td>
                      <td style="font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(b.grand_total_amount)}</td>
                      <td style="font-weight:700;">${Utils.formatCurrency(b.total_paid_amount)}</td>
                      <td>${Utils.getStatusBadge(b.status)}</td>
                      <td>
                        <div style="display:flex; gap:6px;">
                          <button class="btn btn-secondary btn-sm" title="Preview Agreement" onclick="App.previewAgreement('${b.id}')"><i class="fa-solid fa-file-lines"></i> Agreement</button>
                          <button class="btn btn-primary btn-sm" title="View Milestone Ledger" onclick="App.navigate('finance')"><i class="fa-solid fa-receipt"></i> Ledger</button>
                        </div>
                      </td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading bookings: ${e.message}</h3></div>`;
    }
  },

  async openCostSheetCalculator(unitId) {
    try {
      const res = await API.calculateCostSheet(unitId, 0, 1);
      const c = res.cost_sheet;

      const modalBody = `
        <div style="display:flex; flex-direction:column; gap:16px;">
          <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border-subtle); padding-bottom:10px;">
            <div style="font-weight:800; font-size:1.1rem;">Itemized Property Cost Sheet</div>
            <span class="badge badge-available">GST 5% & Stamp Duty 6.6%</span>
          </div>

          <div style="display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Base Cost (${c.super_builtup_area_sqft} sq.ft @ ₹ ${c.base_rate_sqft}/sqft)</span>
              <strong>${Utils.formatCurrency(c.base_amount)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Floor Rise Charges (${c.floor_number}th Floor)</span>
              <strong>${Utils.formatCurrency(c.floor_rise_amount)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Preferential Location Charges (PLC)</span>
              <strong>${Utils.formatCurrency(c.plc_amount)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Covered Car Parking (1 Bay)</span>
              <strong>${Utils.formatCurrency(c.car_parking_charges)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Clubhouse & Infrastructure Charges</span>
              <strong>${Utils.formatCurrency(c.clubhouse_charges)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 0; background:var(--bg-input); padding:8px 12px; border-radius:var(--radius-md);">
              <span style="font-weight:700;">Total Agreement Value</span>
              <strong style="color:var(--emerald-400); font-size:1rem;">${Utils.formatCurrency(c.agreement_cost)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0;">
              <span>GST @ 5%</span>
              <strong>${Utils.formatCurrency(c.gst_amount)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:6px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Stamp Duty & Registration (6.6%)</span>
              <strong>${Utils.formatCurrency(c.stamp_duty_amount)}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:12px; background:rgba(16,185,129,0.1); border-radius:var(--radius-md); border:1px solid rgba(16,185,129,0.3);">
              <span style="font-weight:800; font-size:1rem;">All-Inclusive Grand Total</span>
              <strong style="color:var(--emerald-400); font-size:1.25rem;">${Utils.formatFullCurrency(c.grand_total)}</strong>
            </div>
          </div>
        </div>
      `;

      this.openGenericModal('Itemized Property Cost Sheet Calculator', modalBody);
    } catch (e) {
      Utils.showToast(`Error calculating cost sheet: ${e.message}`, 'error');
    }
  },

  async previewAgreement(bookingId) {
    try {
      const res = await API.getAgreementPreview(bookingId);
      const modalBody = `
        <div style="display:flex; flex-direction:column; gap:14px; font-family:var(--font-sans);">
          <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border-subtle); padding-bottom:8px;">
            <div style="font-weight:800; font-size:1rem; color:#818cf8;">Digital Builder-Buyer Agreement (BBA) Preview</div>
            <span class="badge badge-available">RERA Compliant</span>
          </div>
          <div style="background:var(--bg-input); padding:16px; border-radius:var(--radius-md); font-family:var(--font-mono); font-size:0.75rem; line-height:1.6; max-height:380px; overflow-y:auto; color:var(--text-secondary); white-space:pre-wrap;">
            ${res.agreement_text || 'This Agreement for Sale is entered into between APEX REALTY HOLDINGS LTD and the Allottee...'}
          </div>
          <div style="display:flex; justify-content:flex-end; gap:10px;">
            <button class="btn btn-secondary btn-sm" onclick="Utils.showToast('Copied to clipboard', 'info')"><i class="fa-solid fa-copy"></i> Copy Contract</button>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Exporting official PDF agreement...', 'success')"><i class="fa-solid fa-file-pdf"></i> Download PDF</button>
          </div>
        </div>
      `;

      this.openGenericModal(`Builder-Buyer Agreement - ${bookingId}`, modalBody);
    } catch (e) {
      Utils.showToast(`Error fetching agreement: ${e.message}`, 'error');
    }
  },

  openCreateBookingModal(unitId) {
    const modalBody = `
      <form onsubmit="App.handleCreateBooking(event, '${unitId}')">
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div class="form-group">
            <label class="form-label">Customer Profile *</label>
            <select name="customer_id" class="form-control">
              <option value="cust-ananya">Ananya Deshmukh (KYC Verified)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Payment Plan Schedule *</label>
            <select name="payment_plan" class="form-control">
              <option value="CLP">Construction Linked Payment Plan (CLP)</option>
              <option value="DOWN_PAYMENT">Down Payment Plan (10% Discount)</option>
              <option value="FLEXI">Flexi 50:50 Milestone Plan</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Approved Discount Amount (₹)</label>
            <input type="number" name="discount_amount" class="form-control" value="100000">
          </div>
          <div style="display:flex; justify-content:flex-end; gap:10px;">
            <button type="button" class="btn btn-secondary" onclick="App.closeModal()">Cancel</button>
            <button type="submit" class="btn btn-primary"><i class="fa-solid fa-check"></i> Generate Booking Contract</button>
          </div>
        </div>
      </form>
    `;

    this.openGenericModal('Convert Hold to Confirmed Booking', modalBody);
  },

  async handleCreateBooking(event, unitId) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    try {
      const res = await API.createBooking({
        unit_id: unitId,
        customer_id: data.customer_id,
        payment_plan: data.payment_plan,
        discount_amount: Number(data.discount_amount) || 0,
        parking_count: 1
      });
      Utils.showToast(`Booking ${res.booking.booking_number} created successfully!`, 'success');
      this.closeModal();
      this.navigate('bookings');
    } catch (e) {
      Utils.showToast(`Booking error: ${e.message}`, 'error');
    }
  },

  /* ==========================================================================
     9. Finance, Milestone CLP Ledger & Receipts
     ========================================================================== */
  async renderFinance(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const milestones = await API.getMilestones();
      const transactions = await API.getTransactions();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <!-- Top Action Bar -->
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-money-check-dollar" style="color:var(--emerald-500);"></i> Construction-Linked Milestone Payment Ledger</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Real-time collections, overdue aging calculations & official stamped receipts</div>
            </div>
            <button class="btn btn-emerald" onclick="App.openRecordPaymentModal()"><i class="fa-solid fa-receipt"></i> Record Customer Payment</button>
          </div>

          <!-- Milestones & Transactions Tabs -->
          <div class="grid-2">
            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-bars-progress" style="color:var(--primary-500);"></i> Construction Milestones</div>
              </div>
              <div style="display:flex; flex-direction:column; gap:12px;">
                ${milestones.map(m => `
                  <div style="background:var(--bg-card-subtle); padding:14px; border-radius:var(--radius-md); border:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center;">
                    <div>
                      <div style="font-weight:700; font-size:0.9rem;">${m.milestone_name} (${m.percentage}%)</div>
                      <div style="font-size:0.75rem; color:var(--text-muted); margin-top:2px;">Due on: ${Utils.formatDate(m.due_date)} • Trigger: ${m.construction_stage_trigger || 'Booking'}</div>
                    </div>
                    <div style="text-align:right;">
                      <div style="font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(m.amount)}</div>
                      <div style="margin-top:4px;">${Utils.getStatusBadge(m.status)}</div>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>

            <div class="card">
              <div class="card-header">
                <div class="card-title"><i class="fa-solid fa-receipt" style="color:var(--cyan-500);"></i> Payment Transactions & Tax Receipts</div>
              </div>
              <div class="table-container">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Txn Ref</th>
                      <th>Method</th>
                      <th>Amount</th>
                      <th>Date</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${transactions.map(t => `
                      <tr>
                        <td style="font-weight:700; color:#818cf8;">${t.transaction_reference}</td>
                        <td><span class="badge badge-sold">${t.payment_mode}</span></td>
                        <td style="font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(t.amount)}</td>
                        <td>${Utils.formatDate(t.payment_date)}</td>
                        <td>
                          <button class="btn btn-secondary btn-sm" onclick="App.previewTaxReceipt('${t.id}', '${t.transaction_reference}', ${t.amount})"><i class="fa-solid fa-stamp"></i> Receipt</button>
                        </td>
                      </tr>
                    `).join('')}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      `;
    } catch (err) {
      container.innerHTML = `<div class="card"><h3>Error loading finance ledger: ${err.message}</h3></div>`;
    }
  },

  openRecordPaymentModal() {
    const modalBody = `
      <form onsubmit="App.handleRecordPayment(event)">
        <div style="display:flex; flex-direction:column; gap:14px;">
          <div class="form-group">
            <label class="form-label">Payment Amount (₹) *</label>
            <input type="number" name="amount" class="form-control" required value="1250000">
          </div>
          <div class="grid-2">
            <div class="form-group">
              <label class="form-label">Payment Mode *</label>
              <select name="payment_mode" class="form-control">
                <option value="NEFT">NEFT / RTGS Bank Transfer</option>
                <option value="UPI">UPI Quick Transfer</option>
                <option value="CHEQUE">Cheque / Demand Draft</option>
                <option value="CARD">Credit / Debit Card</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">Transaction Ref / Cheque No *</label>
              <input type="text" name="transaction_reference" class="form-control" required placeholder="HDFC0098765432">
            </div>
          </div>
          <div style="display:flex; justify-content:flex-end; gap:10px;">
            <button type="button" class="btn btn-secondary" onclick="App.closeModal()">Cancel</button>
            <button type="submit" class="btn btn-emerald"><i class="fa-solid fa-check"></i> Record & Generate Stamped Receipt</button>
          </div>
        </div>
      </form>
    `;

    this.openGenericModal('Record Milestone Payment Transaction', modalBody);
  },

  async handleRecordPayment(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    data.amount = Number(data.amount) || 1000000;
    try {
      await API.recordPayment({
        booking_id: 'book-ananya-1402',
        amount: data.amount,
        payment_mode: data.payment_mode,
        transaction_reference: data.transaction_reference,
        bank_name: 'HDFC Bank Ltd'
      });
      Utils.showToast('Payment transaction logged & verified!', 'success');
      this.closeModal();
      this.renderFinance(document.getElementById('app-view'));
    } catch (e) {
      Utils.showToast(`Error recording payment: ${e.message}`, 'error');
    }
  },

  previewTaxReceipt(id, ref, amount) {
    const modalBody = `
      <div style="display:flex; flex-direction:column; gap:16px; font-family:var(--font-sans);">
        <div style="display:flex; justify-content:space-between; border-bottom:2px solid var(--border-card); padding-bottom:12px;">
          <div>
            <div style="font-size:1.2rem; font-weight:800; color:#818cf8;">APEX REALTY HOLDINGS LTD.</div>
            <div style="font-size:0.75rem; color:var(--text-muted);">RERA Reg: PRM/KA/RERA/1251/446/PR/22012026</div>
          </div>
          <div style="text-align:right;">
            <div style="font-weight:800; font-size:1rem; color:var(--emerald-400);">OFFICIAL PAYMENT RECEIPT</div>
            <div style="font-size:0.75rem; color:var(--text-muted);">Ref: ${ref}</div>
          </div>
        </div>

        <div style="display:flex; justify-content:space-between; font-size:0.85rem; padding:8px 0;">
          <div>
            <span style="color:var(--text-muted);">Received From:</span>
            <div style="font-weight:700;">Ananya Deshmukh</div>
          </div>
          <div style="text-align:right;">
            <span style="color:var(--text-muted);">Date of Transaction:</span>
            <div style="font-weight:700;">31 Aug 2026</div>
          </div>
        </div>

        <div style="background:var(--bg-input); padding:16px; border-radius:var(--radius-md); display:flex; justify-content:space-between; align-items:center;">
          <div>
            <div style="font-size:0.8rem; color:var(--text-muted);">Amount Received (NEFT / RTGS)</div>
            <div style="font-size:1.5rem; font-weight:800; color:var(--emerald-400);">${Utils.formatFullCurrency(amount)}</div>
          </div>
          <div style="text-align:center; border:2px dashed var(--emerald-400); padding:8px 14px; border-radius:var(--radius-md); color:var(--emerald-400); font-weight:800; font-size:0.8rem;">
            <i class="fa-solid fa-shield-halved"></i> DIGITALLY VERIFIED
          </div>
        </div>

        <div style="font-size:0.75rem; color:var(--text-muted); line-height:1.4;">
          This is a computer-generated tax receipt under the Real Estate (Regulation and Development) Act. No physical signature required.
        </div>
      </div>
    `;

    this.openGenericModal(`Official Tax Payment Receipt - ${ref}`, modalBody);
  },

  /* ==========================================================================
     10. Broker & Channel Partner Commission Hub
     ========================================================================== */
  async renderCommissions(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const brokers = await API.getBrokers();
      const commissions = await API.getCommissions();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-handshake" style="color:var(--amber-400);"></i> Channel Partner & Broker Commission Ledger</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Tiered commission engine (Base 2.0% + Volume Kickers), QR referral tracking & disbursements</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Broker onboarding form opened', 'info')"><i class="fa-solid fa-user-plus"></i> Onboard Partner</button>
          </div>

          <div class="grid-3">
            ${brokers.map(b => `
              <div class="card" style="display:flex; flex-direction:column; gap:10px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                  <div>
                    <div style="font-weight:800; font-size:1rem; color:var(--text-primary);">${b.company_name}</div>
                    <div style="font-size:0.75rem; color:var(--text-muted);">${b.contact_person} • ${b.phone}</div>
                  </div>
                  <span class="badge badge-hot">${b.tier} Partner</span>
                </div>

                <div style="background:var(--bg-card-subtle); padding:10px; border-radius:var(--radius-md); display:flex; justify-content:space-between; font-size:0.8rem;">
                  <span>Referral Code</span>
                  <strong style="font-family:var(--font-mono); color:#818cf8;">${b.referral_code}</strong>
                </div>

                <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                  <span style="color:var(--text-muted);">Total Deals Closed</span>
                  <strong>${b.total_deals_closed || 3} Units</strong>
                </div>

                <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                  <span style="color:var(--text-muted);">Total Earned Commission</span>
                  <strong style="color:var(--emerald-400);">${Utils.formatCurrency(b.total_commission_earned || 750000)}</strong>
                </div>
              </div>
            `).join('')}
          </div>

          <!-- Commission Ledger Table -->
          <div class="card" style="padding:0; overflow:hidden; margin-top:8px;">
            <div class="table-container">
              <table class="table">
                <thead>
                  <tr>
                    <th>Record Ref</th>
                    <th>Partner / Broker</th>
                    <th>Booking Value</th>
                    <th>Rate %</th>
                    <th>Total Commission</th>
                    <th>Disbursed</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  ${commissions.map(c => `
                    <tr>
                      <td style="font-weight:700; color:#818cf8;">${c.id.substring(0, 12)}</td>
                      <td>${c.broker_name || 'Karan Kapoor'}</td>
                      <td>${Utils.formatCurrency(c.deal_amount)}</td>
                      <td><strong>${c.rate_percentage}%</strong></td>
                      <td style="font-weight:800; color:var(--emerald-400);">${Utils.formatCurrency(c.total_commission_amount)}</td>
                      <td style="font-weight:700;">${Utils.formatCurrency(c.disbursed_amount || 0)}</td>
                      <td>${Utils.getStatusBadge(c.status)}</td>
                      <td>
                        <button class="btn btn-emerald btn-sm" onclick="Utils.showToast('Commission milestone disbursed to broker bank account', 'success')"><i class="fa-solid fa-money-bill-transfer"></i> Disburse</button>
                      </td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading commissions: ${e.message}</h3></div>`;
    }
  },

  /* ==========================================================================
     11. Workflow Automations (IFTTT)
     ========================================================================== */
  async renderWorkflows(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const rules = await API.getWorkflowRules();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-bolt" style="color:var(--amber-400);"></i> Event-Driven Workflow Automation Engine</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Real-time IF-THIS-THEN-THAT triggers for speed-to-lead, notification dispatch & auto-escalation</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Workflow rule creator opened', 'info')"><i class="fa-solid fa-plus"></i> New Automation Rule</button>
          </div>

          <div style="display:flex; flex-direction:column; gap:12px;">
            ${rules.map(r => `
              <div class="card" style="display:flex; align-items:center; justify-content:space-between; padding:18px 24px; flex-wrap:wrap; gap:16px;">
                <div style="display:flex; align-items:center; gap:16px;">
                  <div style="width:40px; height:40px; border-radius:var(--radius-md); background:rgba(99, 102, 241, 0.15); color:#818cf8; display:flex; align-items:center; justify-content:center; font-size:1.2rem;">
                    <i class="fa-solid fa-bolt"></i>
                  </div>
                  <div>
                    <div style="font-weight:800; font-size:1rem; color:var(--text-primary);">${r.name}</div>
                    <div style="font-size:0.8rem; color:var(--text-muted); margin-top:2px;">
                      Trigger: <strong style="color:var(--cyan-400);">${r.trigger_event}</strong> • Executed <span style="color:var(--emerald-400); font-weight:700;">${r.execution_count || 12} times</span>
                    </div>
                  </div>
                </div>

                <div style="display:flex; align-items:center; gap:14px;">
                  <span class="badge badge-${r.is_active ? 'available' : 'sold'}">${r.is_active ? 'Active & Listening' : 'Paused'}</span>
                  <button class="btn btn-secondary btn-sm" onclick="Utils.showToast('Workflow rule status toggled', 'success')"><i class="fa-solid fa-power-off"></i> Toggle</button>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading workflows: ${e.message}</h3></div>`;
    }
  },

  /* ==========================================================================
     12. Document Vault & KYC Manager
     ========================================================================== */
  async renderDocuments(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const docs = await API.getDocuments();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-folder-open" style="color:var(--cyan-500);"></i> KYC Document Vault & Verified Assets</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Encrypted PAN, Aadhaar, Allotment Letters, Title Deeds & Floor Plans</div>
            </div>
            <button class="btn btn-primary btn-sm" onclick="Utils.showToast('Document upload modal opened', 'info')"><i class="fa-solid fa-cloud-arrow-up"></i> Upload Document</button>
          </div>

          <div class="grid-3">
            ${docs.map(d => `
              <div class="card" style="display:flex; flex-direction:column; gap:10px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                  <div style="font-weight:800; font-size:0.95rem; color:var(--text-primary);">${d.title}</div>
                  <span class="badge badge-${d.status === 'VERIFIED' ? 'available' : 'held'}">${d.status}</span>
                </div>
                <div style="font-size:0.75rem; color:var(--text-muted); font-family:var(--font-mono);">${d.document_type} • ${d.file_name || 'document.pdf'}</div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; border-top:1px solid var(--border-subtle); padding-top:8px;">
                  <span style="font-size:0.75rem; color:var(--text-muted);">${Utils.formatDate(d.created_at)}</span>
                  <button class="btn btn-secondary btn-sm" onclick="Utils.showToast('Opening verified document preview...', 'info')"><i class="fa-solid fa-eye"></i> View</button>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading documents: ${e.message}</h3></div>`;
    }
  },

  /* ==========================================================================
     13. Immutable Audit Trail
     ========================================================================== */
  async renderAudit(container) {
    container.innerHTML = `<div style="display:flex; justify-content:center; padding:50px;"><i class="fa-solid fa-spinner fa-spin" style="font-size:2rem; color:var(--primary-500);"></i></div>`;
    try {
      const logs = await API.getAuditLogs();

      container.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card); padding:16px 20px; border-radius:var(--radius-lg); border:var(--glass-border);">
            <div>
              <div style="font-weight:800; font-size:1.1rem; color:var(--text-primary);"><i class="fa-solid fa-shield-halved" style="color:var(--emerald-500);"></i> Regulatory Immutable Audit Trail</div>
              <div style="font-size:0.78rem; color:var(--text-muted);">Real-time tamper-proof event logs for compliance, state transitions & hold locks</div>
            </div>
            <button class="btn btn-secondary btn-sm" onclick="Utils.showToast('Exporting complete audit CSV log...', 'success')"><i class="fa-solid fa-download"></i> Export Audit Log</button>
          </div>

          <div class="card" style="padding:0; overflow:hidden;">
            <div class="table-container">
              <table class="table">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Actor / User</th>
                    <th>Action</th>
                    <th>Entity Type & ID</th>
                    <th>IP Address</th>
                  </tr>
                </thead>
                <tbody>
                  ${logs.map(l => `
                    <tr>
                      <td style="font-size:0.75rem; color:var(--text-muted); font-family:var(--font-mono);">${Utils.formatDateTime(l.created_at)}</td>
                      <td style="font-weight:700;">${l.user_name || 'System Auto-Engine'}</td>
                      <td><span class="badge badge-booked">${l.action}</span></td>
                      <td style="font-family:var(--font-mono); font-size:0.75rem;">${l.entity_type} (${l.entity_id})</td>
                      <td style="font-family:var(--font-mono); font-size:0.75rem; color:var(--text-muted);">${l.ip_address || '127.0.0.1'}</td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="card"><h3>Error loading audit logs: ${e.message}</h3></div>`;
    }
  },

  /* ==========================================================================
     14. Organization & RBAC Settings
     ========================================================================== */
  async renderSettings(container) {
    container.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:20px;">
        <div class="grid-2">
          <div class="card">
            <div class="card-header"><div class="card-title"><i class="fa-solid fa-building-gear" style="color:var(--primary-500);"></i> Organization Profile & RERA</div></div>
            <div style="display:flex; flex-direction:column; gap:12px; font-size:0.85rem;">
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Organization Name</span> <strong>Apex Realty Holdings Ltd.</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">State RERA Jurisdiction</span> <strong>Karnataka RERA</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Primary Currency</span> <strong>INR (₹ Crores & Lakhs)</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Default Hold Duration</span> <strong>30 Minutes TTL Lock</strong></div>
            </div>
          </div>

          <div class="card">
            <div class="card-header"><div class="card-title"><i class="fa-solid fa-user-shield" style="color:var(--emerald-500);"></i> RBAC Role Matrix</div></div>
            <div style="display:flex; flex-direction:column; gap:8px;">
              <div style="display:flex; justify-content:space-between; padding:8px; background:var(--bg-card-subtle); border-radius:var(--radius-md);">
                <span>Super Admin</span> <span class="badge badge-hot">48/48 Permissions</span>
              </div>
              <div style="display:flex; justify-content:space-between; padding:8px; background:var(--bg-card-subtle); border-radius:var(--radius-md);">
                <span>Org Admin / MD</span> <span class="badge badge-booked">44/48 Permissions</span>
              </div>
              <div style="display:flex; justify-content:space-between; padding:8px; background:var(--bg-card-subtle); border-radius:var(--radius-md);">
                <span>Sales Manager</span> <span class="badge badge-available">32/48 Permissions</span>
              </div>
              <div style="display:flex; justify-content:space-between; padding:8px; background:var(--bg-card-subtle); border-radius:var(--radius-md);">
                <span>Sales Agent</span> <span class="badge badge-held">22/48 Permissions</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
  },

  /* ==========================================================================
     15. Dedicated Customer Portal View ("My Home Journey")
     ========================================================================== */
  async renderCustomerPortal(container) {
    container.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:24px;">
        <div style="background:linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(6, 182, 212, 0.15)); border:1px solid rgba(99, 102, 241, 0.3); border-radius:var(--radius-xl); padding:24px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
          <div>
            <span class="badge badge-available"><i class="fa-solid fa-crown"></i> Customer Experience Portal</span>
            <h2 style="font-size:1.6rem; font-weight:800; margin-top:8px;">Welcome to your future home, Ananya!</h2>
            <div style="font-size:0.85rem; color:var(--text-secondary);">Aura Heights Luxury Living • Unit A-1402 • Possession: Dec 2027</div>
          </div>
          <button class="btn btn-emerald" onclick="Utils.showToast('Connecting to your sales specialist Rahul Verma via WhatsApp...', 'success')">
            <i class="fa-brands fa-whatsapp"></i> Chat with Relationship Manager
          </button>
        </div>

        <div class="grid-3">
          <!-- Construction Stage Progress -->
          <div class="card">
            <div class="card-title"><i class="fa-solid fa-helmet-safety" style="color:var(--amber-400);"></i> Live Construction Progress</div>
            <div style="margin-top:16px;">
              <div style="display:flex; justify-content:space-between; font-size:0.85rem; font-weight:700; margin-bottom:8px;">
                <span>Tower A Superstructure (14th Floor)</span>
                <span style="color:var(--amber-400);">65% Complete</span>
              </div>
              <div style="width:100%; height:8px; background:var(--bg-input); border-radius:4px; overflow:hidden;">
                <div style="width:65%; height:100%; background:linear-gradient(90deg, var(--amber-400), var(--emerald-400));"></div>
              </div>
            </div>
            <div style="font-size:0.78rem; color:var(--text-muted); margin-top:16px;">Next Inspection Milestone: Plinth & Brickwork Audit on 15 Oct 2026.</div>
          </div>

          <!-- Unit Specs -->
          <div class="card">
            <div class="card-title"><i class="fa-solid fa-compass-drafting" style="color:var(--cyan-400);"></i> Unit A-1402 Layout</div>
            <div style="margin-top:12px; display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Configuration</span> <strong>3 BHK Luxury</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Carpet Area</span> <strong>1,350 sq.ft</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Facing</span> <strong>East (Vastu Compliant)</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Allocated Parking</span> <strong>Covered Basement B1 #42</strong></div>
            </div>
          </div>

          <!-- Payment Summary -->
          <div class="card">
            <div class="card-title"><i class="fa-solid fa-wallet" style="color:var(--emerald-400);"></i> Payment Ledger</div>
            <div style="margin-top:12px; display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Total Agreement Cost</span> <strong style="color:var(--emerald-400);">₹ 1.25 Cr</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Paid Amount</span> <strong style="color:var(--emerald-400);">₹ 25.00 L</strong></div>
              <div style="display:flex; justify-content:space-between;"><span style="color:var(--text-muted);">Next Milestone Due</span> <strong style="color:var(--amber-400);">₹ 15.00 L (Plinth)</strong></div>
            </div>
            <button class="btn btn-primary btn-sm" style="margin-top:12px; width:100%;" onclick="Utils.showToast('Redirecting to secured payment gateway...', 'info')">
              <i class="fa-solid fa-credit-card"></i> Pay Upcoming Milestone
            </button>
          </div>
        </div>
      </div>
    `;
  },

  /* ==========================================================================
     16. Dedicated Sales Agent Command Center
     ========================================================================== */
  async renderAgentWorkspace(container) {
    container.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:20px;">
        <div class="grid-4">
          <div class="stat-card primary">
            <div class="stat-header"><span class="stat-label">Daily Call Queue</span> <div class="stat-icon primary"><i class="fa-solid fa-phone"></i></div></div>
            <div class="stat-value">14 Calls</div>
            <div class="stat-footer"><span class="stat-delta up">4 Priority Hot Leads</span></div>
          </div>
          <div class="stat-card emerald">
            <div class="stat-header"><span class="stat-label">Quarter Quota Realized</span> <div class="stat-icon emerald"><i class="fa-solid fa-bullseye"></i></div></div>
            <div class="stat-value">₹ 3.8 Cr <span style="font-size:0.9rem; color:var(--text-muted);">/ 5 Cr</span></div>
            <div class="stat-footer"><span class="stat-delta up">76% of Quota Achieved</span></div>
          </div>
          <div class="stat-card amber">
            <div class="stat-header"><span class="stat-label">Site Visits Today</span> <div class="stat-icon amber"><i class="fa-solid fa-car"></i></div></div>
            <div class="stat-value">3 Scheduled</div>
            <div class="stat-footer"><span style="color:var(--amber-400); font-weight:700;">Aura Heights & Skyline</span></div>
          </div>
          <div class="stat-card cyan">
            <div class="stat-header"><span class="stat-label">Pending Quotations</span> <div class="stat-icon cyan"><i class="fa-solid fa-calculator"></i></div></div>
            <div class="stat-value">2 Drafts</div>
            <div class="stat-footer"><span>Ready for customer dispatch</span></div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-header">
              <div class="card-title"><i class="fa-solid fa-list-check" style="color:var(--primary-500);"></i> High-Priority Call Queue</div>
            </div>
            <div style="display:flex; flex-direction:column; gap:10px;">
              <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md);">
                <div>
                  <div style="font-weight:700;">Vikramaditya Rao <span class="badge badge-very-hot">Very Hot (92)</span></div>
                  <div style="font-size:0.75rem; color:var(--text-muted);"><i class="fa-solid fa-clock"></i> Callback requested on 3 BHK Penthouse</div>
                </div>
                <button class="btn btn-emerald btn-sm" onclick="Utils.showToast('Initiating softphone dialer to +91 99888 77665...', 'success')"><i class="fa-solid fa-phone"></i> Dial</button>
              </div>

              <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md);">
                <div>
                  <div style="font-weight:700;">Meera Singhal <span class="badge badge-hot">Hot (78)</span></div>
                  <div style="font-size:0.75rem; color:var(--text-muted);"><i class="fa-solid fa-clock"></i> Send revised cost sheet with 1% discount</div>
                </div>
                <button class="btn btn-emerald btn-sm" onclick="Utils.showToast('Opening cost sheet generator...', 'info')"><i class="fa-solid fa-file-invoice"></i> Quote</button>
              </div>
            </div>
          </div>

          <div class="card">
            <div class="card-header">
              <div class="card-title"><i class="fa-solid fa-car-side" style="color:var(--emerald-500);"></i> Today's Site Visits Dispatch</div>
            </div>
            <div style="display:flex; flex-direction:column; gap:10px;">
              <div style="background:var(--bg-card-subtle); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                <div style="display:flex; justify-content:space-between;">
                  <span style="font-weight:700; color:#818cf8;">Aura Heights Tour</span>
                  <span class="badge badge-held">2:30 PM Today</span>
                </div>
                <div style="font-size:0.78rem; color:var(--text-secondary); margin-top:4px;">Customer: Rajesh & Sunita Goel • Cab pickup confirmed</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
  },

  /* ==========================================================================
     17. Modals & Helpers
     ========================================================================== */
  openPersonaModal() {
    const users = this.state.allUsers || [];
    const modalBody = `
      <div style="display:flex; flex-direction:column; gap:12px;">
        <div style="font-size:0.85rem; color:var(--text-muted);">
          Select an enterprise stakeholder persona to instantly experience role-tailored workflows, permission gates, and dashboards:
        </div>
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${users.map(u => `
            <div style="display:flex; align-items:center; justify-content:space-between; padding:12px 16px; background:var(--bg-card-subtle); border-radius:var(--radius-md); border:1px solid var(--border-subtle); cursor:pointer; transition:all 0.2s;" onclick="App.switchPersona('${u.id}')">
              <div style="display:flex; align-items:center; gap:12px;">
                <div style="width:36px; height:36px; border-radius:50%; background:linear-gradient(135deg, #6366f1, #06b6d4); display:flex; align-items:center; justify-content:center; font-weight:800; color:white;">
                  ${u.full_name.charAt(0)}
                </div>
                <div>
                  <div style="font-weight:700; font-size:0.9rem;">${u.full_name}</div>
                  <div style="font-size:0.75rem; color:var(--text-muted);">${u.email}</div>
                </div>
              </div>
              <span class="badge badge-booked">${u.role}</span>
            </div>
          `).join('')}
        </div>
      </div>
    `;

    this.openGenericModal('Switch System Stakeholder Persona', modalBody);
  },

  openGenericModal(title, bodyHtml) {
    const backdrop = document.getElementById('generic-modal-backdrop');
    const titleEl = document.getElementById('generic-modal-title');
    const bodyEl = document.getElementById('generic-modal-body');

    if (backdrop && titleEl && bodyEl) {
      titleEl.textContent = title;
      bodyEl.innerHTML = bodyHtml;
      backdrop.classList.add('open');
    }
  },

  closeModal() {
    const backdrop = document.getElementById('generic-modal-backdrop');
    if (backdrop) backdrop.classList.remove('open');
  },

  handleGlobalSearch(query) {
    if (!query || query.length < 2) return;
    console.log("[Global Search]:", query);
  }
};

window.App = App;

// Bootstrap on DOM Ready
document.addEventListener('DOMContentLoaded', () => {
  App.init();
});
