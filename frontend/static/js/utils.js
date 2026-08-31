/**
 * PropNexus Frontend Utilities & Formatters
 */

const Utils = {
  // Currency Formatter - INR Lakhs & Crores with fallback
  formatCurrency(amount) {
    if (amount === null || amount === undefined || isNaN(amount)) return '₹ 0';
    const num = Number(amount);
    if (num >= 10000000) {
      return `₹ ${(num / 10000000).toFixed(2)} Cr`;
    } else if (num >= 100000) {
      return `₹ ${(num / 100000).toFixed(2)} L`;
    } else {
      return `₹ ${num.toLocaleString('en-IN')}`;
    }
  },

  formatFullCurrency(amount) {
    if (amount === null || amount === undefined || isNaN(amount)) return '₹ 0';
    return `₹ ${Number(amount).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
  },

  formatArea(sqft) {
    if (!sqft) return '0 sq.ft';
    return `${Number(sqft).toLocaleString('en-IN')} sq.ft`;
  },

  formatDate(dateStr) {
    if (!dateStr) return '-';
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString('en-IN', {
        day: 'numeric',
        month: 'short',
        year: 'numeric'
      });
    } catch {
      return dateStr;
    }
  },

  formatDateTime(dateStr) {
    if (!dateStr) return '-';
    try {
      const d = new Date(dateStr);
      return d.toLocaleString('en-IN', {
        day: 'numeric',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return dateStr;
    }
  },

  formatSeconds(seconds) {
    if (seconds <= 0) return '00:00';
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  },

  getScoreBadge(score) {
    const s = Number(score) || 0;
    if (s >= 85) return `<span class="badge badge-very-hot"><i class="fa-solid fa-fire"></i> Very Hot (${s})</span>`;
    if (s >= 65) return `<span class="badge badge-hot"><i class="fa-solid fa-bolt"></i> Hot (${s})</span>`;
    if (s >= 40) return `<span class="badge badge-warm"><i class="fa-solid fa-circle-dot"></i> Warm (${s})</span>`;
    return `<span class="badge badge-cold"><i class="fa-solid fa-snowflake"></i> Cold (${s})</span>`;
  },

  getStatusBadge(status) {
    const st = (status || '').toUpperCase();
    switch (st) {
      case 'AVAILABLE':
        return `<span class="badge badge-available"><i class="fa-solid fa-check"></i> Available</span>`;
      case 'HELD':
        return `<span class="badge badge-held"><i class="fa-solid fa-clock"></i> Held</span>`;
      case 'RESERVED':
        return `<span class="badge badge-reserved"><i class="fa-solid fa-bookmark"></i> Reserved</span>`;
      case 'BOOKED':
        return `<span class="badge badge-booked"><i class="fa-solid fa-file-signature"></i> Booked</span>`;
      case 'SOLD':
        return `<span class="badge badge-sold"><i class="fa-solid fa-lock"></i> Sold</span>`;
      case 'NEW':
        return `<span class="badge badge-available">New</span>`;
      case 'QUALIFIED':
        return `<span class="badge badge-booked">Qualified</span>`;
      case 'CONTACTED':
        return `<span class="badge badge-held">Contacted</span>`;
      case 'SCHEDULED':
        return `<span class="badge badge-held">Scheduled</span>`;
      case 'COMPLETED':
        return `<span class="badge badge-available">Completed</span>`;
      case 'PAID':
        return `<span class="badge badge-available">Paid</span>`;
      case 'OVERDUE':
        return `<span class="badge badge-very-hot">Overdue</span>`;
      case 'DUE':
        return `<span class="badge badge-held">Due</span>`;
      default:
        return `<span class="badge badge-cold">${status}</span>`;
    }
  },

  showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    let icon = 'fa-info-circle';
    if (type === 'success') icon = 'fa-check-circle';
    if (type === 'error') icon = 'fa-exclamation-triangle';
    if (type === 'warning') icon = 'fa-exclamation-circle';

    toast.innerHTML = `
      <i class="fa-solid ${icon}" style="font-size: 1.2rem;"></i>
      <div style="flex: 1; font-size: 0.85rem; font-weight: 500;">${message}</div>
      <button style="background:none; border:none; color:inherit; cursor:pointer; opacity:0.6;" onclick="this.parentElement.remove()">
        <i class="fa-solid fa-times"></i>
      </button>
    `;

    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }
};

window.Utils = Utils;
