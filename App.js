import React, { useState, useEffect } from 'react';
import axios from 'axios';
import '@/App.css';
import { useAuth, LoginPage } from '@/AuthContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Always send cookies
axios.defaults.withCredentials = true;

function App() {
  const { user, loading: authLoading, logout } = useAuth();
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [currentBrand, setCurrentBrand] = useState(null);
  const [leads, setLeads] = useState([]);
  const [brandFunnels, setBrandFunnels] = useState({});
  const [selectedLead, setSelectedLead] = useState(null);
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [showAddLeadModal, setShowAddLeadModal] = useState(false);
  const [showWhatsAppModal, setShowWhatsAppModal] = useState(false);
  const [showEditLeadModal, setShowEditLeadModal] = useState(false);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [emailHistory, setEmailHistory] = useState([]);
  const [whatsappHistory, setWhatsappHistory] = useState([]);
  const [callHistory, setCallHistory] = useState([]);
  const [leadEnrollments, setLeadEnrollments] = useState([]);
  const [leadNotes, setLeadNotes] = useState([]);
  const [loading, setLoading] = useState(false);

  // Fetch brand funnels - only after user is authenticated
  useEffect(() => {
    if (user) {
      fetchBrandFunnels();
    }
  }, [user]);

  // Fetch leads when brand changes
  useEffect(() => {
    if (user && currentBrand) {
      fetchLeads(currentBrand.id);
    }
  }, [user, currentBrand]);

  // Show login if not authenticated
  if (authLoading) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg-base)' }}>
        <div className="loading-spinner"></div>
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  // Brand data
  const brands = [
    {
      id: 'optimaviz',
      name: 'Optimaviz',
      logo: '/logos/optimaviz.png',
      color: 'var(--brand-optimaviz)',
    },
    {
      id: 'taskgo',
      name: 'TaskGo',
      logo: '/logos/taskgo.png',
      color: 'var(--brand-taskgo)',
    },
    {
      id: 'idao',
      name: 'IDAO',
      logo: '/logos/idao.png',
      color: 'var(--brand-idao)',
    },
    {
      id: 'optimaclean',
      name: 'OptimaClean',
      logo: '/logos/optimaclean.png',
      color: 'var(--brand-optimaclean)',
    },
    {
      id: 'nestwise',
      name: 'NestWise',
      logo: '/logos/nestwise.png',
      color: 'var(--brand-nestwise)',
    }
  ];

  const fetchBrandFunnels = async () => {
    try {
      const response = await axios.get(`${API}/brand-funnels`);
      const funnelsMap = {};
      response.data.forEach(funnel => {
        funnelsMap[funnel.brand_id] = funnel;
      });
      setBrandFunnels(funnelsMap);
    } catch (error) {
      console.error('Error fetching brand funnels:', error);
    }
  };

  const fetchLeads = async (brandId) => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/leads?brand_id=${brandId}`);
      setLeads(response.data);
    } catch (error) {
      console.error('Error fetching leads:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchLeadHistory = async (leadId) => {
    try {
      const [emails, whatsapp, calls, enrollments, notes] = await Promise.all([
        axios.get(`${API}/emails/history/${leadId}`),
        axios.get(`${API}/whatsapp/history/${leadId}`),
        axios.get(`${API}/calls/history/${leadId}`),
        axios.get(`${API}/enrollments/lead/${leadId}`),
        axios.get(`${API}/leads/${leadId}/notes`)
      ]);
      setEmailHistory(emails.data);
      setWhatsappHistory(whatsapp.data);
      setCallHistory(calls.data);
      setLeadEnrollments(enrollments.data);
      setLeadNotes(notes.data);
    } catch (error) {
      console.error('Error fetching lead history:', error);
    }
  };

  const openBrandPage = (brand) => {
    setCurrentBrand(brand);
    setCurrentPage(brand.id);
  };

  const openLeadDetails = async (lead) => {
    setSelectedLead(lead);
    await fetchLeadHistory(lead.id);
  };

  const closeLeadDetails = () => {
    setSelectedLead(null);
    setEmailHistory([]);
    setWhatsappHistory([]);
    setCallHistory([]);
    setLeadEnrollments([]);
    setLeadNotes([]);
  };

  // Email Modal Component
  const EmailModal = () => {
    const [subject, setSubject] = useState('');
    const [content, setContent] = useState('');
    const [sending, setSending] = useState(false);

    const sendEmail = async () => {
      if (!selectedLead || !subject || !content) return;
      
      setSending(true);
      try {
        await axios.post(`${API}/emails/send`, {
          lead_id: selectedLead.id,
          subject,
          html_content: content
        });
        alert('Email sent successfully!');
        setShowEmailModal(false);
        setSubject('');
        setContent('');
        await fetchLeadHistory(selectedLead.id);
      } catch (error) {
        alert('Failed to send email: ' + (error.response?.data?.detail || error.message));
      } finally {
        setSending(false);
      }
    };

    return (
      <div className="modal-overlay" style={{ display: showEmailModal ? 'flex' : 'none' }}>
        <div className="modal-content" style={{ maxWidth: '700px', width: '90%' }}>
          <div className="modal-header">
            <h3><i className="fas fa-envelope"></i> Send Email to {selectedLead?.name}</h3>
            <button className="modal-close" onClick={() => setShowEmailModal(false)}>×</button>
          </div>
          <div className="modal-body">
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                To: {selectedLead?.email}
              </label>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Subject
              </label>
              <input
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Email subject"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px'
                }}
              />
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Message
              </label>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="Email content (HTML supported)"
                rows="10"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontFamily: 'inherit',
                  resize: 'vertical'
                }}
              />
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-ghost" onClick={() => setShowEmailModal(false)}>
              Cancel
            </button>
            <button 
              className="btn btn-primary" 
              onClick={sendEmail}
              disabled={sending || !subject || !content}
            >
              {sending ? 'Sending...' : <><i className="fas fa-paper-plane"></i> Send Email</>}
            </button>
          </div>
        </div>
      </div>
    );
  };

  // WhatsApp Modal Component
  const WhatsAppModal = () => {
    const [message, setMessage] = useState('');
    const [sending, setSending] = useState(false);

    const sendWhatsApp = async () => {
      if (!selectedLead || !message) return;
      
      setSending(true);
      try {
        await axios.post(`${API}/whatsapp/send`, {
          lead_id: selectedLead.id,
          message
        });
        alert('WhatsApp message queued! (Twilio setup required)');
        setShowWhatsAppModal(false);
        setMessage('');
        await fetchLeadHistory(selectedLead.id);
      } catch (error) {
        alert('Failed to send WhatsApp: ' + (error.response?.data?.detail || error.message));
      } finally {
        setSending(false);
      }
    };

    return (
      <div className="modal-overlay" style={{ display: showWhatsAppModal ? 'flex' : 'none' }}>
        <div className="modal-content" style={{ maxWidth: '600px', width: '90%' }}>
          <div className="modal-header">
            <h3><i className="fab fa-whatsapp"></i> Send WhatsApp to {selectedLead?.name}</h3>
            <button className="modal-close" onClick={() => setShowWhatsAppModal(false)}>×</button>
          </div>
          <div className="modal-body">
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                To: {selectedLead?.phone}
              </label>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Message
              </label>
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="WhatsApp message"
                rows="6"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontFamily: 'inherit',
                  resize: 'vertical'
                }}
              />
            </div>
            <div style={{ 
              padding: '12px',
              background: 'oklch(from var(--info) l c h / 0.1)',
              borderRadius: '8px',
              fontSize: '12px',
              color: 'var(--text-secondary)'
            }}>
              <i className="fas fa-info-circle"></i> Note: Twilio WhatsApp credentials required. Configure in backend/.env
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-ghost" onClick={() => setShowWhatsAppModal(false)}>
              Cancel
            </button>
            <button 
              className="btn btn-primary" 
              onClick={sendWhatsApp}
              disabled={sending || !message}
              style={{ background: '#25D366' }}
            >
              {sending ? 'Sending...' : <><i className="fab fa-whatsapp"></i> Send WhatsApp</>}
            </button>
          </div>
        </div>
      </div>
    );
  };

  // Add Lead Modal Component
  const AddLeadModal = () => {
    const [formData, setFormData] = useState({
      name: '',
      email: '',
      phone: '',
      funnel_stage: '',
      notes: ''
    });

    const addLead = async () => {
      if (!currentBrand || !formData.name || !formData.email || !formData.phone || !formData.funnel_stage) {
        alert('Please fill all required fields');
        return;
      }

      try {
        await axios.post(`${API}/leads`, {
          brand_id: currentBrand.id,
          brand_name: currentBrand.name,
          ...formData,
          tags: [],
          custom_fields: {}
        });
        alert('Lead added successfully!');
        setShowAddLeadModal(false);
        setFormData({ name: '', email: '', phone: '', funnel_stage: '', notes: '' });
        fetchLeads(currentBrand.id);
      } catch (error) {
        alert('Failed to add lead: ' + (error.response?.data?.detail || error.message));
      }
    };

    const funnel = brandFunnels[currentBrand?.id];

    return (
      <div className="modal-overlay" style={{ display: showAddLeadModal ? 'flex' : 'none' }}>
        <div className="modal-content" style={{ maxWidth: '600px', width: '90%' }}>
          <div className="modal-header">
            <h3><i className="fas fa-user-plus"></i> Add New Lead - {currentBrand?.name}</h3>
            <button className="modal-close" onClick={() => setShowAddLeadModal(false)}>×</button>
          </div>
          <div className="modal-body">
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Name *
              </label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                placeholder="Lead name"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px'
                }}
              />
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Email *
              </label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({...formData, email: e.target.value})}
                placeholder="email@example.com"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px'
                }}
              />
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Phone *
              </label>
              <input
                type="tel"
                value={formData.phone}
                onChange={(e) => setFormData({...formData, phone: e.target.value})}
                placeholder="+1234567890"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px'
                }}
              />
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Funnel Stage *
              </label>
              <select
                value={formData.funnel_stage}
                onChange={(e) => setFormData({...formData, funnel_stage: e.target.value})}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px'
                }}
              >
                <option value="">Select stage</option>
                {funnel?.stages.map(stage => (
                  <option key={stage} value={stage}>{stage}</option>
                ))}
              </select>
            </div>
            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Notes
              </label>
              <textarea
                value={formData.notes}
                onChange={(e) => setFormData({...formData, notes: e.target.value})}
                placeholder="Additional notes..."
                rows="3"
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  border: '1px solid var(--border)',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontFamily: 'inherit',
                  resize: 'vertical'
                }}
              />
            </div>
          </div>
          <div className="modal-footer">
            <button className="btn btn-ghost" onClick={() => setShowAddLeadModal(false)}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={addLead}>
              <i className="fas fa-plus"></i> Add Lead
            </button>
          </div>
        </div>
      </div>
    );
  };

  // Lead Details Panel Component
  const LeadDetailsPanel = () => {
    if (!selectedLead) return null;

    const makeCall = async () => {
      try {
        await axios.post(`${API}/calls/log`, {
          lead_id: selectedLead.id,
          notes: 'Call initiated from CRM'
        });
        // Open tel: link for click-to-call
        window.location.href = `tel:${selectedLead.phone}`;
        await fetchLeadHistory(selectedLead.id);
      } catch (error) {
        console.error('Error logging call:', error);
      }
    };

    return (
      <div className="lead-details-panel">
        <div className="lead-details-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flex: 1 }}>
            <div style={{
              width: '60px',
              height: '60px',
              borderRadius: '12px',
              background: `oklch(from ${currentBrand.color} l c h / 0.15)`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: currentBrand.color,
              fontWeight: '700',
              fontSize: '24px'
            }}>
              {selectedLead.name.charAt(0)}
            </div>
            <div>
              <h3 style={{ fontSize: '20px', fontWeight: '700', marginBottom: '4px' }}>
                {selectedLead.name}
              </h3>
              <div style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                <span className="pill pill-blue" style={{ marginRight: '8px' }}>
                  {selectedLead.funnel_stage}
                </span>
                {selectedLead.email}
              </div>
            </div>
          </div>
          <button className="modal-close" onClick={closeLeadDetails}>×</button>
        </div>

        <div className="lead-details-body">
          <div className="lead-details-actions">
            <button className="btn btn-primary btn-sm" onClick={() => setShowEmailModal(true)}>
              <i className="fas fa-envelope"></i> Email
            </button>
            <button 
              className="btn btn-ghost btn-sm" 
              onClick={makeCall}
              style={{ borderColor: 'var(--success)', color: 'var(--success)' }}
            >
              <i className="fas fa-phone"></i> Call
            </button>
            <button 
              className="btn btn-ghost btn-sm" 
              onClick={() => setShowWhatsAppModal(true)}
              style={{ borderColor: '#25D366', color: '#25D366' }}
            >
              <i className="fab fa-whatsapp"></i> WhatsApp
            </button>
            <button 
              className="btn btn-ghost btn-sm" 
              onClick={() => setShowEditLeadModal(true)}
              style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
            >
              <i className="fas fa-edit"></i> Edit
            </button>
          </div>

          <div className="lead-details-info">
            <h4><i className="fas fa-info-circle"></i> Contact Information</h4>
            <div className="info-row">
              <span className="info-label">Email:</span>
              <span className="info-value">{selectedLead.email}</span>
            </div>
            <div className="info-row">
              <span className="info-label">Phone:</span>
              <span className="info-value">{selectedLead.phone}</span>
            </div>
            <div className="info-row">
              <span className="info-label">Stage:</span>
              <span className="info-value">{selectedLead.funnel_stage}</span>
            </div>
            {selectedLead.notes && (
              <div className="info-row">
                <span className="info-label">Notes:</span>
                <span className="info-value">{selectedLead.notes}</span>
              </div>
            )}
            {selectedLead.custom_fields && Object.keys(selectedLead.custom_fields).length > 0 && (
              <>
                <h5 style={{ fontSize: '12px', marginTop: '16px', marginBottom: '8px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                  Custom Fields
                </h5>
                {Object.entries(selectedLead.custom_fields).map(([key, value]) => (
                  <div key={key} className="info-row">
                    <span className="info-label">{key}:</span>
                    <span className="info-value">{String(value)}</span>
                  </div>
                ))}
              </>
            )}
          </div>

          <LeadNotesSection leadId={selectedLead.id} notes={leadNotes} onUpdate={() => fetchLeadHistory(selectedLead.id)} />

          <div className="lead-details-history">
            <h4><i className="fas fa-history"></i> Activity History</h4>
            
            {leadEnrollments.length > 0 && (
              <div className="history-section">
                <h5><i className="fas fa-envelope-open-text"></i> Email Sequences ({leadEnrollments.length})</h5>
                {leadEnrollments.map((enr, idx) => (
                  <div key={idx} className="history-item">
                    <div className="history-item-header">
                      <strong>{enr.sequence_name || 'Sequence'}</strong>
                      <span className={`pill pill-${enr.status === 'active' ? 'green' : enr.status === 'completed' ? 'blue' : 'amber'}`}>
                        {enr.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>
                      Step {enr.current_step}/{enr.total_steps || '?'}
                      {enr.next_send_at && enr.status === 'active' && (
                        <span> · Next: {new Date(enr.next_send_at).toLocaleDateString()}</span>
                      )}
                    </div>
                    <div style={{ 
                      marginTop: '6px',
                      height: '4px', 
                      background: 'var(--border)', 
                      borderRadius: '2px',
                      overflow: 'hidden'
                    }}>
                      <div style={{
                        width: `${enr.total_steps ? (enr.current_step / enr.total_steps) * 100 : 0}%`,
                        height: '100%',
                        background: 'var(--accent)',
                        transition: 'width 0.3s'
                      }}></div>
                    </div>
                  </div>
                ))}
              </div>
            )}
            
            {emailHistory.length > 0 && (
              <div className="history-section">
                <h5><i className="fas fa-envelope"></i> Emails ({emailHistory.length})</h5>
                {emailHistory.map((email, idx) => (
                  <div key={idx} className="history-item">
                    <div className="history-item-header">
                      <strong>{email.subject}</strong>
                      <span className={`pill pill-${email.status === 'sent' ? 'green' : email.status === 'failed' ? 'red' : 'amber'}`}>
                        {email.status}
                      </span>
                    </div>
                    <div className="history-item-date">
                      {new Date(email.sent_at).toLocaleString()}
                      {email.sequence_step && (
                        <span style={{ marginLeft: '8px' }}>
                          · Sequence Step {email.sequence_step}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {callHistory.length > 0 && (
              <div className="history-section">
                <h5><i className="fas fa-phone"></i> Calls ({callHistory.length})</h5>
                {callHistory.map((call, idx) => (
                  <div key={idx} className="history-item">
                    <div className="history-item-header">
                      <strong>Call to {call.phone_number}</strong>
                      <span className="pill pill-green">{call.status}</span>
                    </div>
                    <div className="history-item-date">
                      {new Date(call.created_at).toLocaleString()}
                    </div>
                    {call.notes && <div className="history-item-notes">{call.notes}</div>}
                  </div>
                ))}
              </div>
            )}

            {whatsappHistory.length > 0 && (
              <div className="history-section">
                <h5><i className="fab fa-whatsapp"></i> WhatsApp ({whatsappHistory.length})</h5>
                {whatsappHistory.map((msg, idx) => (
                  <div key={idx} className="history-item">
                    <div className="history-item-header">
                      <strong>{msg.direction === 'outbound' ? 'Sent' : 'Received'}</strong>
                      <span className="pill pill-blue">{msg.status}</span>
                    </div>
                    <div className="history-item-message">{msg.message}</div>
                    <div className="history-item-date">
                      {new Date(msg.created_at).toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {emailHistory.length === 0 && callHistory.length === 0 && whatsappHistory.length === 0 && leadEnrollments.length === 0 && (
              <div style={{ textAlign: 'center', padding: '30px', color: 'var(--text-muted)' }}>
                No activity yet
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="App">
      {/* Sidebar */}
      <div className="sidebar">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">O</div>
          <span>Optima CRM</span>
        </div>

        <div 
          className={`nav-item ${currentPage === 'dashboard' ? 'active' : ''}`}
          onClick={() => setCurrentPage('dashboard')}
        >
          <i className="fas fa-th-large"></i>
          <span>Dashboard</span>
        </div>

        <div style={{ 
          fontSize: '11px', 
          fontWeight: '700', 
          color: 'var(--text-muted)', 
          padding: '20px 16px 8px',
          textTransform: 'uppercase',
          letterSpacing: '0.5px'
        }}>
          Brands
        </div>

        {brands.map(brand => (
          <div 
            key={brand.id}
            className={`nav-item ${currentPage === brand.id ? 'active' : ''}`}
            onClick={() => openBrandPage(brand)}
          >
            <img 
              src={brand.logo} 
              alt={brand.name}
              style={{ width: '18px', height: '18px', objectFit: 'contain' }}
            />
            <span>{brand.name}</span>
          </div>
        ))}

        <div 
          className={`nav-item ${currentPage === 'calls' ? 'active' : ''}`}
          onClick={() => setCurrentPage('calls')}
          style={{ marginTop: '20px' }}
        >
          <i className="fas fa-phone"></i>
          <span>Call Center</span>
        </div>

        {user.role === 'admin' && (
          <div 
            className={`nav-item ${currentPage === 'users' ? 'active' : ''}`}
            onClick={() => setCurrentPage('users')}
          >
            <i className="fas fa-users-cog"></i>
            <span>User Management</span>
          </div>
        )}

        {/* User profile + logout at bottom */}
        <div style={{ marginTop: 'auto', paddingTop: '16px', borderTop: '1px solid var(--border)' }}>
          <div style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '36px',
              height: '36px',
              borderRadius: '50%',
              background: 'linear-gradient(135deg, var(--accent), var(--brand-optimaviz))',
              color: 'white',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: '700',
              fontSize: '14px'
            }}>
              {user.name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: '13px', fontWeight: '600', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {user.name}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                {user.role}
              </div>
            </div>
          </div>
          <button
            onClick={logout}
            data-testid="logout-btn"
            style={{
              width: '100%',
              padding: '10px 16px',
              background: 'transparent',
              border: '1px solid var(--border)',
              borderRadius: '8px',
              cursor: 'pointer',
              fontSize: '13px',
              fontWeight: '500',
              color: 'var(--text-secondary)',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              justifyContent: 'center',
              transition: 'all 0.2s'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'oklch(from var(--error) l c h / 0.1)';
              e.currentTarget.style.color = 'var(--error)';
              e.currentTarget.style.borderColor = 'oklch(from var(--error) l c h / 0.3)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = 'var(--text-secondary)';
              e.currentTarget.style.borderColor = 'var(--border)';
            }}
          >
            <i className="fas fa-sign-out-alt"></i> Sign Out
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="main">
        <div className="topbar">
          <h2>
            {currentPage === 'dashboard' ? 'Dashboard' : 
             currentPage === 'calls' ? 'Call Center' :
             currentPage === 'users' ? 'User Management' :
             currentBrand?.name || 'Dashboard'}
          </h2>
          <div className="topbar-actions">
            {currentBrand && (
              <>
                <button className="btn btn-ghost btn-sm" onClick={() => setShowUploadModal(true)}>
                  <i className="fas fa-file-upload"></i> Upload CSV/Excel
                </button>
                <button className="btn btn-ghost btn-sm" onClick={() => setShowAddLeadModal(true)}>
                  <i className="fas fa-plus"></i> Add Lead
                </button>
              </>
            )}
            <button className="btn btn-primary btn-sm" onClick={() => setCurrentPage('calls')}>
              <i className="fas fa-phone"></i> Dialler
            </button>
          </div>
        </div>

        <div className="content">
          {/* Dashboard Page */}
          {currentPage === 'dashboard' && <DashboardPage brands={brands} />}

          {/* Brand Pages */}
          {currentBrand && currentPage === currentBrand.id && (
            <BrandPage 
              brand={currentBrand}
              leads={leads}
              funnel={brandFunnels[currentBrand.id]}
              loading={loading}
              onLeadClick={openLeadDetails}
            />
          )}

          {/* Call Center Page */}
          {currentPage === 'calls' && <CallCenterPage />}

          {/* User Management Page */}
          {currentPage === 'users' && user.role === 'admin' && <UserManagementPage />}
        </div>
      </div>

      {/* Modals */}
      <EmailModal />
      <WhatsAppModal />
      <AddLeadModal />
      {selectedLead && <LeadDetailsPanel />}
      {showEditLeadModal && selectedLead && (
        <EditLeadModal 
          lead={selectedLead}
          funnel={brandFunnels[selectedLead.brand_id]}
          onClose={() => setShowEditLeadModal(false)}
          onSaved={(updated) => {
            setSelectedLead(updated);
            setShowEditLeadModal(false);
            if (currentBrand) fetchLeads(currentBrand.id);
          }}
        />
      )}
      {showUploadModal && currentBrand && (
        <UploadLeadsModal
          brand={currentBrand}
          funnel={brandFunnels[currentBrand.id]}
          onClose={() => setShowUploadModal(false)}
          onUploaded={() => {
            setShowUploadModal(false);
            fetchLeads(currentBrand.id);
          }}
        />
      )}

      {/* Font Awesome */}
      <link 
        rel="stylesheet" 
        href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"
      />
    </div>
  );
}

// Dashboard Page Component
const DashboardPage = ({ brands }) => {
  const [brandStats, setBrandStats] = useState({});
  const [totalEmails, setTotalEmails] = useState(0);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const allLeads = await axios.get(`${API}/leads`);
      const allEmails = await axios.get(`${API}/emails/history`);
      
      const stats = {};
      brands.forEach(brand => {
        const brandLeads = allLeads.data.filter(l => l.brand_id === brand.id);
        const brandEmails = allEmails.data.filter(e => e.brand_id === brand.id);
        stats[brand.id] = {
          totalLeads: brandLeads.length,
          emailsSent: brandEmails.filter(e => e.status === 'sent').length,
          stages: brandLeads.reduce((acc, lead) => {
            acc[lead.funnel_stage] = (acc[lead.funnel_stage] || 0) + 1;
            return acc;
          }, {})
        };
      });
      setBrandStats(stats);
      setTotalEmails(allEmails.data.length);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    }
  };

  return (
    <div className="page active">
      <div className="stat-grid">
        {brands.map(brand => (
          <div key={brand.id} className="stat-card">
            <div className="brand-logo-container">
              <img src={brand.logo} alt={brand.name} className="brand-logo" />
            </div>
            <div className="brand-name">{brand.name}</div>
            <div className="stat-num">{brandStats[brand.id]?.totalLeads || 0}</div>
            <div className="stat-sub">Total leads</div>
            <div 
              className="brand-bar" 
              style={{ 
                background: brand.color, 
                width: (brandStats[brand.id]?.totalLeads || 0) > 0 ? '100%' : '0' 
              }}
            ></div>
          </div>
        ))}
      </div>

      {/* Email Sequences Section */}
      <div className="email-sequences-section">
        <div className="email-sequences-header">
          <h3>
            <i className="fas fa-envelope-open-text" style={{ color: 'var(--accent)' }}></i>
            Email Sequences Overview
          </h3>
          <div className="pill pill-blue">
            {totalEmails} Total Emails
          </div>
        </div>

        <div className="email-sequences-grid">
          {brands.map(brand => {
            const stats = brandStats[brand.id] || { totalLeads: 0, emailsSent: 0 };
            const completion = stats.totalLeads > 0 
              ? Math.round((stats.emailsSent / (stats.totalLeads * 4)) * 100) 
              : 0;
            return (
              <div key={brand.id} className="email-sequence-card">
                <div className="email-sequence-brand">
                  <div className="email-sequence-brand-logo">
                    <img src={brand.logo} alt={brand.name} />
                  </div>
                  <div>
                    <div className="email-sequence-brand-name">{brand.name}</div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      Automated outreach flow
                    </div>
                  </div>
                </div>

                <div className="email-sequence-stats">
                  <div className="email-sequence-stat">
                    <div className="email-sequence-stat-label">Sent</div>
                    <div className="email-sequence-stat-value" style={{ color: brand.color }}>
                      {stats.emailsSent}
                    </div>
                  </div>
                  <div className="email-sequence-stat">
                    <div className="email-sequence-stat-label">Leads</div>
                    <div className="email-sequence-stat-value">
                      {stats.totalLeads}
                    </div>
                  </div>
                </div>

                <div className="email-sequence-progress">
                  <div className="email-sequence-progress-label">
                    <span>Engagement Rate</span>
                    <span style={{ fontWeight: '600' }}>{completion}%</span>
                  </div>
                  <div className="email-sequence-progress-bar">
                    <div 
                      className="email-sequence-progress-fill"
                      style={{ 
                        width: `${completion}%`,
                        background: brand.color
                      }}
                    ></div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div style={{ 
        background: 'var(--bg-card)', 
        padding: '32px', 
        borderRadius: '16px', 
        border: '1px solid var(--border)',
        textAlign: 'center'
      }}>
        <i className="fas fa-rocket" style={{ fontSize: '48px', color: 'var(--accent)', marginBottom: '16px', display: 'block' }}></i>
        <h3 style={{ fontSize: '20px', fontWeight: '700', marginBottom: '8px' }}>
          Multi-Brand CRM with Email & WhatsApp Integration
        </h3>
        <p style={{ color: 'var(--text-muted)', marginBottom: '16px' }}>
          Click on a brand to manage leads, send emails, make calls, and send WhatsApp messages
        </p>
        <a 
          href="/optima-crm.zip" 
          download="optima-crm.zip"
          data-testid="download-project-btn"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            padding: '12px 24px',
            background: 'var(--accent)',
            color: 'white',
            borderRadius: '10px',
            textDecoration: 'none',
            fontSize: '14px',
            fontWeight: '600',
            transition: 'all 0.2s'
          }}
        >
          <i className="fas fa-download"></i> Download Project Source Code
        </a>
        <p style={{ color: 'var(--text-muted)', fontSize: '12px', marginTop: '12px' }}>
          Full source code (backend + frontend) — includes setup README
        </p>
      </div>
    </div>
  );
};

// Brand Page Component
const BrandPage = ({ brand, leads, funnel, loading, onLeadClick }) => {
  const [selectedStage, setSelectedStage] = useState('all');
  const [activeTab, setActiveTab] = useState('leads');
  const [sequences, setSequences] = useState([]);
  const [showSequenceBuilder, setShowSequenceBuilder] = useState(false);
  const [editingSequence, setEditingSequence] = useState(null);
  const [showEnrollModal, setShowEnrollModal] = useState(false);
  const [selectedSequence, setSelectedSequence] = useState(null);
  const [brandColumns, setBrandColumns] = useState([]);
  const [showColumnsModal, setShowColumnsModal] = useState(false);

  useEffect(() => {
    if (activeTab === 'sequences') {
      fetchSequences();
    }
  }, [activeTab, brand]);

  useEffect(() => {
    fetchBrandColumns();
  }, [brand]);

  const fetchSequences = async () => {
    try {
      const response = await axios.get(`${API}/sequences?brand_id=${brand.id}`);
      setSequences(response.data);
    } catch (error) {
      console.error('Error fetching sequences:', error);
    }
  };

  const fetchBrandColumns = async () => {
    try {
      const response = await axios.get(`${API}/brands/${brand.id}/custom-fields`);
      setBrandColumns(response.data);
    } catch (error) {
      console.error('Error fetching brand columns:', error);
    }
  };

  const filteredLeads = selectedStage === 'all' 
    ? leads 
    : leads.filter(lead => lead.funnel_stage === selectedStage);

  const leadsByStage = funnel?.stages.reduce((acc, stage) => {
    acc[stage] = leads.filter(lead => lead.funnel_stage === stage).length;
    return acc;
  }, {}) || {};

  const deleteSequence = async (seqId) => {
    if (!window.confirm('Delete this sequence? Active enrollments will be cancelled.')) return;
    try {
      await axios.delete(`${API}/sequences/${seqId}`);
      fetchSequences();
    } catch (error) {
      alert('Failed to delete sequence');
    }
  };

  return (
    <div className="page active">
      {/* Brand Header */}
      <div style={{ 
        background: 'var(--bg-card)', 
        padding: '24px 28px', 
        borderRadius: '16px', 
        border: '1px solid var(--border)',
        marginBottom: '24px',
        display: 'flex',
        alignItems: 'center',
        gap: '20px',
        flexWrap: 'wrap'
      }}>
        <div style={{
          width: '72px',
          height: '72px',
          background: 'white',
          borderRadius: '14px',
          border: '1px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '10px',
          boxShadow: 'var(--shadow-md)',
          flexShrink: 0
        }}>
          <img src={brand.logo} alt={brand.name} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />
        </div>
        <div style={{ flex: '1 1 250px', minWidth: 0 }}>
          <h2 style={{ fontSize: '26px', fontWeight: '700', marginBottom: '6px' }}>
            {brand.name}
          </h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
            {leads.length} leads across {funnel?.stages.length || 0} funnel stages · {brandColumns.length} custom columns
          </p>
        </div>
        <button 
          className="btn btn-ghost btn-sm"
          onClick={() => setShowColumnsModal(true)}
          data-testid="manage-columns-btn"
          style={{ 
            borderColor: brand.color, 
            color: brand.color,
            flexShrink: 0,
            whiteSpace: 'nowrap'
          }}
        >
          <i className="fas fa-columns"></i> Manage Columns
        </button>
      </div>

      {/* Tabs */}
      <div style={{ 
        display: 'flex', 
        gap: '4px', 
        marginBottom: '24px',
        borderBottom: '2px solid var(--border)'
      }}>
        <button
          onClick={() => setActiveTab('leads')}
          style={{
            padding: '12px 24px',
            background: 'transparent',
            border: 'none',
            borderBottom: activeTab === 'leads' ? `3px solid ${brand.color}` : '3px solid transparent',
            color: activeTab === 'leads' ? brand.color : 'var(--text-secondary)',
            fontWeight: '600',
            fontSize: '14px',
            cursor: 'pointer',
            marginBottom: '-2px'
          }}
        >
          <i className="fas fa-users"></i> Leads ({leads.length})
        </button>
        <button
          onClick={() => setActiveTab('sequences')}
          style={{
            padding: '12px 24px',
            background: 'transparent',
            border: 'none',
            borderBottom: activeTab === 'sequences' ? `3px solid ${brand.color}` : '3px solid transparent',
            color: activeTab === 'sequences' ? brand.color : 'var(--text-secondary)',
            fontWeight: '600',
            fontSize: '14px',
            cursor: 'pointer',
            marginBottom: '-2px'
          }}
        >
          <i className="fas fa-envelope-open-text"></i> Email Sequences ({sequences.length})
        </button>
      </div>

      {/* LEADS TAB */}
      {activeTab === 'leads' && (
        <>
          {/* Funnel Pipeline */}
          {funnel && (
            <div style={{ marginBottom: '24px' }}>
              <h3 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '16px' }}>
                <i className="fas fa-filter"></i> Funnel Pipeline
              </h3>
              <div style={{ display: 'flex', gap: '12px', overflowX: 'auto', paddingBottom: '8px' }}>
                <div 
                  className={`funnel-stage-card ${selectedStage === 'all' ? 'active' : ''}`}
                  onClick={() => setSelectedStage('all')}
                >
                  <div className="funnel-stage-name">All Leads</div>
                  <div className="funnel-stage-count">{leads.length}</div>
                </div>
                {funnel.stages.map(stage => (
                  <div 
                    key={stage}
                    className={`funnel-stage-card ${selectedStage === stage ? 'active' : ''}`}
                    onClick={() => setSelectedStage(stage)}
                  >
                    <div className="funnel-stage-name">{stage}</div>
                    <div className="funnel-stage-count">{leadsByStage[stage] || 0}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Leads Table */}
          <div className="table-wrap">
            {loading ? (
              <div className="loading">
                <div className="loading-spinner"></div>
                Loading leads...
              </div>
            ) : filteredLeads.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '60px 20px' }}>
                <i className="fas fa-inbox" style={{ fontSize: '64px', color: 'var(--text-muted)', opacity: 0.3, marginBottom: '16px', display: 'block' }}></i>
                <h4 style={{ fontSize: '18px', fontWeight: '600', marginBottom: '8px' }}>
                  No leads in {selectedStage === 'all' ? 'this brand' : selectedStage}
                </h4>
                <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
                  Add your first lead to get started
                </p>
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Stage</th>
                    {brandColumns.map(col => (
                      <th key={col.id} style={{ background: `oklch(from ${brand.color} l c h / 0.05)` }}>
                        {col.field_name}
                      </th>
                    ))}
                    <th>Tags</th>
                    <th>Added</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredLeads.map(lead => (
                    <tr key={lead.id} onClick={() => onLeadClick(lead)} style={{ cursor: 'pointer' }}>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                          <div style={{
                            width: '36px',
                            height: '36px',
                            borderRadius: '8px',
                            background: `oklch(from ${brand.color} l c h / 0.15)`,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            color: brand.color,
                            fontWeight: '600',
                            fontSize: '14px'
                          }}>
                            {lead.name.charAt(0)}
                          </div>
                          <span style={{ fontWeight: '600' }}>{lead.name}</span>
                        </div>
                      </td>
                      <td style={{ fontSize: '13px' }}>{lead.email}</td>
                      <td style={{ fontSize: '13px' }}>{lead.phone}</td>
                      <td><span className="pill pill-blue">{lead.funnel_stage}</span></td>
                      {brandColumns.map(col => (
                        <td key={col.id} style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                          {lead.custom_fields?.[col.field_name] || '—'}
                        </td>
                      ))}
                      <td>
                        {lead.tags.slice(0, 2).map(tag => (
                          <span key={tag} className="pill pill-amber" style={{ marginRight: '4px', fontSize: '11px' }}>
                            {tag}
                          </span>
                        ))}
                      </td>
                      <td style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                        {new Date(lead.created_at).toLocaleDateString()}
                      </td>
                      <td>
                        <button className="btn btn-ghost btn-sm" style={{ padding: '6px 12px' }}>
                          <i className="fas fa-eye"></i>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}

      {/* SEQUENCES TAB */}
      {activeTab === 'sequences' && (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div>
              <h3 style={{ fontSize: '18px', fontWeight: '700', marginBottom: '4px' }}>
                Automated Email Sequences
              </h3>
              <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                Drip campaigns that automatically send emails based on funnel stage
              </p>
            </div>
            <button 
              className="btn btn-primary"
              onClick={() => { setEditingSequence(null); setShowSequenceBuilder(true); }}
              style={{ background: brand.color }}
            >
              <i className="fas fa-plus"></i> New Sequence
            </button>
          </div>

          {sequences.length === 0 ? (
            <div style={{ 
              background: 'var(--bg-card)', 
              padding: '60px 20px', 
              borderRadius: '16px', 
              border: '2px dashed var(--border)',
              textAlign: 'center'
            }}>
              <i className="fas fa-envelope-open-text" style={{ 
                fontSize: '64px', 
                color: brand.color, 
                opacity: 0.5, 
                marginBottom: '16px', 
                display: 'block' 
              }}></i>
              <h4 style={{ fontSize: '18px', fontWeight: '600', marginBottom: '8px' }}>
                No Email Sequences Yet
              </h4>
              <p style={{ color: 'var(--text-muted)', fontSize: '14px', marginBottom: '20px' }}>
                Create your first automated email sequence to nurture leads
              </p>
              <button 
                className="btn btn-primary"
                onClick={() => { setEditingSequence(null); setShowSequenceBuilder(true); }}
                style={{ background: brand.color }}
              >
                <i className="fas fa-plus"></i> Create Sequence
              </button>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(380px, 1fr))', gap: '20px' }}>
              {sequences.map(seq => (
                <div key={seq.id} style={{
                  background: 'var(--bg-card)',
                  border: '1px solid var(--border)',
                  borderRadius: '16px',
                  padding: '24px',
                  boxShadow: 'var(--shadow)',
                  transition: 'all 0.2s'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                    <div style={{ flex: 1 }}>
                      <h4 style={{ fontSize: '16px', fontWeight: '700', marginBottom: '4px' }}>
                        {seq.name}
                      </h4>
                      {seq.description && (
                        <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>
                          {seq.description}
                        </p>
                      )}
                    </div>
                    <span className={`pill pill-${seq.active ? 'green' : 'amber'}`}>
                      {seq.active ? 'Active' : 'Inactive'}
                    </span>
                  </div>

                  {seq.trigger_stage && (
                    <div style={{ 
                      padding: '8px 12px', 
                      background: `oklch(from ${brand.color} l c h / 0.1)`, 
                      borderRadius: '8px',
                      fontSize: '12px',
                      marginBottom: '12px'
                    }}>
                      <i className="fas fa-bolt" style={{ color: brand.color }}></i>
                      <strong> Auto-trigger:</strong> {seq.trigger_stage}
                    </div>
                  )}

                  <div style={{ marginBottom: '16px' }}>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', fontWeight: '600' }}>
                      {seq.steps?.length || 0} STEPS
                    </div>
                    {seq.steps?.slice(0, 4).map((step, idx) => (
                      <div key={idx} style={{ 
                        display: 'flex', 
                        alignItems: 'center', 
                        gap: '10px',
                        padding: '6px 0',
                        fontSize: '12px'
                      }}>
                        <div style={{
                          width: '24px',
                          height: '24px',
                          borderRadius: '50%',
                          background: brand.color,
                          color: 'white',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontWeight: '700',
                          fontSize: '11px',
                          flexShrink: 0
                        }}>
                          {idx + 1}
                        </div>
                        <div style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {step.name}
                        </div>
                        <div style={{ color: 'var(--text-muted)', fontSize: '11px' }}>
                          {step.delay_days === 0 ? 'Day 0' : `+${step.delay_days}d`}
                        </div>
                      </div>
                    ))}
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button 
                      className="btn btn-primary btn-sm" 
                      style={{ flex: 1, background: brand.color }}
                      onClick={() => { setSelectedSequence(seq); setShowEnrollModal(true); }}
                    >
                      <i className="fas fa-user-plus"></i> Enroll Leads
                    </button>
                    <button 
                      className="btn btn-ghost btn-sm"
                      onClick={() => { setEditingSequence(seq); setShowSequenceBuilder(true); }}
                    >
                      <i className="fas fa-edit"></i>
                    </button>
                    <button 
                      className="btn btn-ghost btn-sm"
                      onClick={() => deleteSequence(seq.id)}
                      style={{ color: 'var(--error)' }}
                    >
                      <i className="fas fa-trash"></i>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* Sequence Builder Modal */}
      {showSequenceBuilder && (
        <SequenceBuilderModal 
          brand={brand}
          funnel={funnel}
          sequence={editingSequence}
          onClose={() => setShowSequenceBuilder(false)}
          onSaved={() => { setShowSequenceBuilder(false); fetchSequences(); }}
        />
      )}

      {/* Enroll Leads Modal */}
      {showEnrollModal && (
        <EnrollLeadsModal 
          brand={brand}
          sequence={selectedSequence}
          leads={leads}
          onClose={() => setShowEnrollModal(false)}
          onEnrolled={() => setShowEnrollModal(false)}
        />
      )}
      {showColumnsModal && (
        <ManageColumnsModal
          brand={brand}
          columns={brandColumns}
          onClose={() => setShowColumnsModal(false)}
          onUpdated={fetchBrandColumns}
        />
      )}
    </div>
  );
};

// ==================== MANAGE COLUMNS MODAL ====================
const ManageColumnsModal = ({ brand, columns, onClose, onUpdated }) => {
  const [newField, setNewField] = useState({ field_name: '', field_type: 'text', required: false });
  const [adding, setAdding] = useState(false);

  const addColumn = async () => {
    if (!newField.field_name.trim()) return alert('Column name is required');
    setAdding(true);
    try {
      await axios.post(`${API}/brands/${brand.id}/custom-fields`, {
        brand_id: brand.id,
        field_name: newField.field_name.trim(),
        field_type: newField.field_type,
        options: [],
        required: newField.required
      });
      setNewField({ field_name: '', field_type: 'text', required: false });
      onUpdated();
    } catch (error) {
      alert('Failed to add column: ' + (error.response?.data?.detail || error.message));
    } finally {
      setAdding(false);
    }
  };

  const deleteColumn = async (fieldId, fieldName) => {
    if (!window.confirm(`Delete column "${fieldName}"? This won't remove existing values from leads.`)) return;
    try {
      await axios.delete(`${API}/custom-fields/${fieldId}`);
      onUpdated();
    } catch (error) {
      alert('Failed to delete: ' + (error.response?.data?.detail || error.message));
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '700px', width: '95%', maxHeight: '90vh' }}>
        <div className="modal-header">
          <h3>
            <i className="fas fa-columns"></i>
            Manage Columns - {brand.name}
          </h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ 
            padding: '14px',
            background: 'oklch(from var(--info) l c h / 0.1)',
            borderRadius: '10px',
            fontSize: '13px',
            marginBottom: '20px'
          }}>
            <i className="fas fa-info-circle"></i> Custom columns appear in the leads table and edit forms for all leads under <strong>{brand.name}</strong>. Existing lead data is preserved when columns are added/removed.
          </div>

          {/* Add New Column */}
          <div style={{ 
            background: 'oklch(99% 0.002 280)',
            padding: '16px',
            borderRadius: '12px',
            border: '1px solid var(--border)',
            marginBottom: '20px'
          }}>
            <h4 style={{ fontSize: '14px', fontWeight: '700', marginBottom: '12px' }}>
              <i className="fas fa-plus" style={{ color: brand.color }}></i> Add New Column
            </h4>
            <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr auto', gap: '8px', marginBottom: '10px' }}>
              <input
                type="text"
                value={newField.field_name}
                onChange={(e) => setNewField({...newField, field_name: e.target.value})}
                placeholder="Column name (e.g., Company, City, Source)"
                data-testid="new-column-name"
                style={{ padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '13px' }}
              />
              <select
                value={newField.field_type}
                onChange={(e) => setNewField({...newField, field_type: e.target.value})}
                style={{ padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '13px' }}
              >
                <option value="text">Text</option>
                <option value="number">Number</option>
                <option value="date">Date</option>
                <option value="select">Dropdown</option>
              </select>
              <button 
                className="btn btn-primary btn-sm" 
                onClick={addColumn}
                disabled={adding || !newField.field_name.trim()}
                data-testid="add-column-btn"
                style={{ background: brand.color }}
              >
                {adding ? '...' : <><i className="fas fa-plus"></i> Add</>}
              </button>
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: 'var(--text-secondary)' }}>
              <input
                type="checkbox"
                checked={newField.required}
                onChange={(e) => setNewField({...newField, required: e.target.checked})}
              />
              Required field
            </label>
          </div>

          {/* Existing Columns */}
          <h4 style={{ fontSize: '14px', fontWeight: '700', marginBottom: '12px' }}>
            Existing Columns ({columns.length})
          </h4>
          {columns.length === 0 ? (
            <div style={{ 
              textAlign: 'center', 
              padding: '40px 20px',
              color: 'var(--text-muted)',
              background: 'var(--bg-base)',
              borderRadius: '12px',
              border: '2px dashed var(--border)'
            }}>
              <i className="fas fa-columns" style={{ fontSize: '32px', marginBottom: '12px', display: 'block', opacity: 0.5 }}></i>
              No custom columns yet. Add your first one above!
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {columns.map(col => (
                <div key={col.id} style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '12px 16px',
                  background: 'var(--bg-card)',
                  border: '1px solid var(--border)',
                  borderRadius: '10px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <i className={`fas fa-${col.field_type === 'number' ? 'hashtag' : col.field_type === 'date' ? 'calendar' : col.field_type === 'select' ? 'list' : 'font'}`} style={{ color: brand.color }}></i>
                    <div>
                      <div style={{ fontWeight: '600', fontSize: '14px' }}>{col.field_name}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {col.field_type}{col.required && ' · Required'}
                      </div>
                    </div>
                  </div>
                  <button 
                    onClick={() => deleteColumn(col.id, col.field_name)}
                    className="btn btn-ghost btn-sm"
                    style={{ color: 'var(--error)' }}
                  >
                    <i className="fas fa-trash"></i>
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="modal-footer">
          <button className="btn btn-primary" onClick={onClose} style={{ background: brand.color }}>
            <i className="fas fa-check"></i> Done
          </button>
        </div>
      </div>
    </div>
  );
};

// Sequence Builder Modal
const SequenceBuilderModal = ({ brand, funnel, sequence, onClose, onSaved }) => {
  const [name, setName] = useState(sequence?.name || '');
  const [description, setDescription] = useState(sequence?.description || '');
  const [triggerStage, setTriggerStage] = useState(sequence?.trigger_stage || '');
  const [active, setActive] = useState(sequence?.active ?? true);
  const [steps, setSteps] = useState(sequence?.steps || [
    { step_number: 1, name: 'Welcome Email', subject: '', html_content: '', delay_days: 0 }
  ]);
  const [saving, setSaving] = useState(false);

  const addStep = () => {
    setSteps([...steps, {
      step_number: steps.length + 1,
      name: `Email ${steps.length + 1}`,
      subject: '',
      html_content: '',
      delay_days: 3
    }]);
  };

  const updateStep = (idx, field, value) => {
    const newSteps = [...steps];
    newSteps[idx] = { ...newSteps[idx], [field]: value };
    setSteps(newSteps);
  };

  const removeStep = (idx) => {
    if (steps.length === 1) return;
    setSteps(steps.filter((_, i) => i !== idx).map((s, i) => ({ ...s, step_number: i + 1 })));
  };

  const saveSequence = async () => {
    if (!name || steps.some(s => !s.subject || !s.html_content)) {
      alert('Please fill all required fields');
      return;
    }

    setSaving(true);
    try {
      const payload = {
        brand_id: brand.id,
        brand_name: brand.name,
        name,
        description,
        trigger_stage: triggerStage || null,
        active,
        steps
      };

      if (sequence) {
        await axios.put(`${API}/sequences/${sequence.id}`, payload);
      } else {
        await axios.post(`${API}/sequences`, payload);
      }
      onSaved();
    } catch (error) {
      alert('Failed to save sequence: ' + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '900px', width: '95%', maxHeight: '90vh' }}>
        <div className="modal-header">
          <h3>
            <i className="fas fa-envelope-open-text"></i> 
            {sequence ? 'Edit' : 'Create'} Email Sequence
          </h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
              Sequence Name *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., New Lead Welcome Series"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
              Description
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief description of this sequence"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '20px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Auto-Trigger Stage
              </label>
              <select
                value={triggerStage}
                onChange={(e) => setTriggerStage(e.target.value)}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              >
                <option value="">No auto-trigger (manual only)</option>
                {funnel?.stages.map(stage => (
                  <option key={stage} value={stage}>{stage}</option>
                ))}
              </select>
              <p style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                Auto-enroll leads when they enter this stage
              </p>
            </div>

            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
                Status
              </label>
              <select
                value={active ? 'active' : 'inactive'}
                onChange={(e) => setActive(e.target.value === 'active')}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              >
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
              </select>
            </div>
          </div>

          <div style={{ marginBottom: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h4 style={{ fontSize: '15px', fontWeight: '700' }}>Email Steps</h4>
            <button className="btn btn-ghost btn-sm" onClick={addStep}>
              <i className="fas fa-plus"></i> Add Step
            </button>
          </div>

          {steps.map((step, idx) => (
            <div key={idx} style={{ 
              background: 'oklch(99% 0.002 280)', 
              padding: '16px', 
              borderRadius: '12px', 
              border: '1px solid var(--border)',
              marginBottom: '12px'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{
                    width: '28px',
                    height: '28px',
                    borderRadius: '50%',
                    background: brand.color,
                    color: 'white',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: '700',
                    fontSize: '13px'
                  }}>
                    {idx + 1}
                  </div>
                  <input
                    type="text"
                    value={step.name}
                    onChange={(e) => updateStep(idx, 'name', e.target.value)}
                    placeholder="Step name"
                    style={{ border: 'none', background: 'transparent', fontSize: '14px', fontWeight: '600', flex: 1 }}
                  />
                </div>
                {steps.length > 1 && (
                  <button onClick={() => removeStep(idx)} className="btn btn-ghost btn-sm" style={{ color: 'var(--error)' }}>
                    <i className="fas fa-trash"></i>
                  </button>
                )}
              </div>

              <div style={{ marginBottom: '8px' }}>
                <input
                  type="text"
                  value={step.subject}
                  onChange={(e) => updateStep(idx, 'subject', e.target.value)}
                  placeholder="Subject line (use {{name}} for personalization)"
                  style={{ width: '100%', padding: '8px 10px', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '13px' }}
                />
              </div>

              <div style={{ marginBottom: '8px' }}>
                <textarea
                  value={step.html_content}
                  onChange={(e) => updateStep(idx, 'html_content', e.target.value)}
                  placeholder="Email content (HTML supported, use {{name}} for personalization)"
                  rows="4"
                  style={{ width: '100%', padding: '8px 10px', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '13px', fontFamily: 'monospace', resize: 'vertical' }}
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <label style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  Delay:
                </label>
                <input
                  type="number"
                  value={step.delay_days}
                  onChange={(e) => updateStep(idx, 'delay_days', parseInt(e.target.value) || 0)}
                  min="0"
                  style={{ width: '80px', padding: '6px 10px', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '13px' }}
                />
                <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                  days after {idx === 0 ? 'enrollment' : 'previous step'}
                </span>
              </div>
            </div>
          ))}
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={saveSequence} disabled={saving} style={{ background: brand.color }}>
            {saving ? 'Saving...' : <><i className="fas fa-save"></i> Save Sequence</>}
          </button>
        </div>
      </div>
    </div>
  );
};

// Enroll Leads Modal
const EnrollLeadsModal = ({ brand, sequence, leads, onClose, onEnrolled }) => {
  const [selectedLeads, setSelectedLeads] = useState([]);
  const [enrolling, setEnrolling] = useState(false);

  const toggleLead = (leadId) => {
    setSelectedLeads(prev => 
      prev.includes(leadId) ? prev.filter(id => id !== leadId) : [...prev, leadId]
    );
  };

  const selectAll = () => {
    setSelectedLeads(leads.map(l => l.id));
  };

  const deselectAll = () => {
    setSelectedLeads([]);
  };

  const enrollSelected = async () => {
    if (selectedLeads.length === 0) {
      alert('Please select at least one lead');
      return;
    }

    setEnrolling(true);
    try {
      const response = await axios.post(`${API}/enrollments/bulk-enroll`, {
        lead_ids: selectedLeads,
        sequence_id: sequence.id
      });
      alert(`✓ Enrolled ${response.data.enrolled_count} leads (${response.data.skipped_count} already enrolled)`);
      onEnrolled();
    } catch (error) {
      alert('Failed to enroll: ' + (error.response?.data?.detail || error.message));
    } finally {
      setEnrolling(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '700px', width: '95%', maxHeight: '85vh' }}>
        <div className="modal-header">
          <h3>
            <i className="fas fa-user-plus"></i>
            Enroll Leads in "{sequence?.name}"
          </h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ 
            padding: '12px',
            background: 'oklch(from var(--info) l c h / 0.1)',
            borderRadius: '8px',
            fontSize: '13px',
            marginBottom: '16px'
          }}>
            <i className="fas fa-info-circle"></i> Selected leads will receive the first email immediately, then follow the sequence schedule.
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
            <div style={{ fontSize: '14px', fontWeight: '600' }}>
              {selectedLeads.length} of {leads.length} selected
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button className="btn btn-ghost btn-sm" onClick={selectAll}>Select All</button>
              <button className="btn btn-ghost btn-sm" onClick={deselectAll}>Clear</button>
            </div>
          </div>

          <div style={{ maxHeight: '400px', overflowY: 'auto', border: '1px solid var(--border)', borderRadius: '8px' }}>
            {leads.map(lead => (
              <div 
                key={lead.id}
                onClick={() => toggleLead(lead.id)}
                style={{
                  padding: '12px 16px',
                  borderBottom: '1px solid var(--border)',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '12px',
                  background: selectedLeads.includes(lead.id) ? `oklch(from ${brand.color} l c h / 0.05)` : 'transparent'
                }}
              >
                <input
                  type="checkbox"
                  checked={selectedLeads.includes(lead.id)}
                  onChange={() => {}}
                  style={{ width: '18px', height: '18px' }}
                />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: '600', fontSize: '14px' }}>{lead.name}</div>
                  <div style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{lead.email}</div>
                </div>
                <span className="pill pill-blue" style={{ fontSize: '11px' }}>{lead.funnel_stage}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button 
            className="btn btn-primary" 
            onClick={enrollSelected} 
            disabled={enrolling || selectedLeads.length === 0}
            style={{ background: brand.color }}
          >
            {enrolling ? 'Enrolling...' : <><i className="fas fa-paper-plane"></i> Enroll {selectedLeads.length} Lead{selectedLeads.length !== 1 ? 's' : ''}</>}
          </button>
        </div>
      </div>
    </div>
  );
};

// Call Center Page Component
const CallCenterPage = () => {
  const [showDialler, setShowDialler] = useState(false);
  const [dialNumber, setDialNumber] = useState('');
  const [allLeads, setAllLeads] = useState([]);
  const [callHistory, setCallHistory] = useState([]);
  const [selectedBrand, setSelectedBrand] = useState('all');

  const brandsList = [
    { id: 'all', name: 'All Brands', color: 'var(--accent)' },
    { id: 'optimaviz', name: 'Optimaviz', color: 'var(--brand-optimaviz)' },
    { id: 'taskgo', name: 'TaskGo', color: 'var(--brand-taskgo)' },
    { id: 'idao', name: 'IDAO', color: 'var(--brand-idao)' },
    { id: 'optimaclean', name: 'OptimaClean', color: 'var(--brand-optimaclean)' },
    { id: 'nestwise', name: 'NestWise', color: 'var(--brand-nestwise)' }
  ];

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [leadsRes, callsRes] = await Promise.all([
        axios.get(`${API}/leads`),
        axios.get(`${API}/calls/history`)
      ]);
      setAllLeads(leadsRes.data);
      setCallHistory(callsRes.data);
    } catch (error) {
      console.error('Error fetching call center data:', error);
    }
  };

  const handleDial = (number, leadId) => {
    if (leadId) {
      axios.post(`${API}/calls/log`, {
        lead_id: leadId,
        notes: 'Call initiated from Dialler'
      }).then(() => fetchData());
    }
    window.location.href = `tel:${number}`;
  };

  const addDigit = (digit) => {
    setDialNumber(prev => prev + digit);
  };

  const clearDial = () => setDialNumber('');

  const filteredLeads = selectedBrand === 'all' 
    ? allLeads 
    : allLeads.filter(l => l.brand_id === selectedBrand);

  const filteredCalls = selectedBrand === 'all'
    ? callHistory
    : callHistory.filter(c => c.brand_id === selectedBrand);

  return (
    <div className="page active">
      {/* Stats */}
      <div className="stat-grid" style={{ marginBottom: '24px' }}>
        <div className="stat-card">
          <div className="brand-name">Total Calls</div>
          <div className="stat-num">{callHistory.length}</div>
          <div className="stat-sub">All time</div>
          <div className="brand-bar" style={{ background: 'var(--accent)', width: '100%' }}></div>
        </div>
        <div className="stat-card">
          <div className="brand-name">Total Leads</div>
          <div className="stat-num">{allLeads.length}</div>
          <div className="stat-sub">Across all brands</div>
          <div className="brand-bar" style={{ background: 'var(--success)', width: '100%' }}></div>
        </div>
        <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => setShowDialler(!showDialler)}>
          <div className="brand-name">Quick Dialler</div>
          <div className="stat-num" style={{ fontSize: '24px', marginTop: '12px' }}>
            <i className="fas fa-phone"></i> Open
          </div>
          <div className="stat-sub">Click to dial</div>
          <div className="brand-bar" style={{ background: 'var(--brand-taskgo)', width: '100%' }}></div>
        </div>
      </div>

      {/* Brand Filter */}
      <div style={{ display: 'flex', gap: '10px', marginBottom: '20px', flexWrap: 'wrap' }}>
        {brandsList.map(b => (
          <button
            key={b.id}
            onClick={() => setSelectedBrand(b.id)}
            className={`btn ${selectedBrand === b.id ? 'btn-primary' : 'btn-ghost'} btn-sm`}
            style={selectedBrand === b.id ? { background: b.color } : {}}
          >
            {b.name}
          </button>
        ))}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: showDialler ? '1fr 360px' : '1fr', gap: '20px' }}>
        {/* Leads by Brand */}
        <div>
          <div className="section-header">
            <h2><i className="fas fa-phone-alt"></i> Leads to Call</h2>
            <span className="count">{filteredLeads.length} leads</span>
          </div>
          <div className="table-wrap">
            {filteredLeads.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                No leads to call
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Brand</th>
                    <th>Phone</th>
                    <th>Stage</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredLeads.slice(0, 20).map(lead => (
                    <tr key={lead.id}>
                      <td><strong>{lead.name}</strong></td>
                      <td><span className="pill pill-blue">{lead.brand_name}</span></td>
                      <td style={{ fontSize: '13px' }}>{lead.phone}</td>
                      <td><span className="pill pill-amber">{lead.funnel_stage}</span></td>
                      <td>
                        <button 
                          className="btn btn-primary btn-sm"
                          onClick={() => handleDial(lead.phone, lead.id)}
                          style={{ background: 'var(--success)' }}
                        >
                          <i className="fas fa-phone"></i> Call
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Recent Calls */}
          <div className="section-header" style={{ marginTop: '24px' }}>
            <h2><i className="fas fa-history"></i> Recent Calls</h2>
            <span className="count">{filteredCalls.length} calls</span>
          </div>
          <div className="table-wrap">
            {filteredCalls.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '30px', color: 'var(--text-muted)' }}>
                No calls logged yet
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Phone</th>
                    <th>Status</th>
                    <th>Notes</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredCalls.slice(0, 10).map(call => (
                    <tr key={call.id}>
                      <td style={{ fontSize: '13px', fontWeight: '600' }}>{call.phone_number}</td>
                      <td><span className="pill pill-green">{call.status}</span></td>
                      <td style={{ fontSize: '13px', color: 'var(--text-muted)' }}>{call.notes || '—'}</td>
                      <td style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                        {new Date(call.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Dialler Panel */}
        {showDialler && (
          <div style={{ 
            background: 'var(--bg-card)',
            border: '1px solid var(--border)',
            borderRadius: '16px',
            padding: '24px',
            boxShadow: 'var(--shadow-md)',
            height: 'fit-content',
            position: 'sticky',
            top: '100px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
              <h3 style={{ fontSize: '18px', fontWeight: '700' }}>
                <i className="fas fa-headset" style={{ color: 'var(--accent)' }}></i> Dialler
              </h3>
              <button className="modal-close" onClick={() => setShowDialler(false)}>×</button>
            </div>

            <input
              type="tel"
              value={dialNumber}
              onChange={(e) => setDialNumber(e.target.value)}
              placeholder="+1 (000) 000-0000"
              style={{
                width: '100%',
                padding: '14px 16px',
                fontSize: '20px',
                fontWeight: '600',
                border: '2px solid var(--border)',
                borderRadius: '10px',
                marginBottom: '20px',
                textAlign: 'center',
                fontFamily: 'monospace'
              }}
            />

            <div style={{ 
              display: 'grid', 
              gridTemplateColumns: 'repeat(3, 1fr)', 
              gap: '10px',
              marginBottom: '20px'
            }}>
              {['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#'].map(digit => (
                <button
                  key={digit}
                  onClick={() => addDigit(digit)}
                  style={{
                    padding: '16px',
                    fontSize: '22px',
                    fontWeight: '600',
                    background: 'var(--bg-base)',
                    border: '1px solid var(--border)',
                    borderRadius: '10px',
                    cursor: 'pointer',
                    transition: 'all 0.2s'
                  }}
                  onMouseEnter={(e) => {
                    e.target.style.background = 'oklch(from var(--accent) l c h / 0.1)';
                    e.target.style.borderColor = 'var(--accent)';
                  }}
                  onMouseLeave={(e) => {
                    e.target.style.background = 'var(--bg-base)';
                    e.target.style.borderColor = 'var(--border)';
                  }}
                >
                  {digit}
                </button>
              ))}
            </div>

            <div style={{ display: 'flex', gap: '10px' }}>
              <button
                onClick={() => handleDial(dialNumber, null)}
                disabled={!dialNumber}
                style={{
                  flex: 1,
                  padding: '14px',
                  background: dialNumber ? 'var(--success)' : 'var(--border)',
                  color: 'white',
                  border: 'none',
                  borderRadius: '10px',
                  fontSize: '16px',
                  fontWeight: '600',
                  cursor: dialNumber ? 'pointer' : 'not-allowed',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px'
                }}
              >
                <i className="fas fa-phone"></i> Call
              </button>
              <button
                onClick={clearDial}
                style={{
                  padding: '14px 20px',
                  background: 'var(--bg-base)',
                  border: '1px solid var(--border)',
                  borderRadius: '10px',
                  cursor: 'pointer'
                }}
              >
                <i className="fas fa-backspace"></i>
              </button>
            </div>

            <div style={{ 
              marginTop: '20px',
              padding: '12px',
              background: 'oklch(from var(--info) l c h / 0.1)',
              borderRadius: '8px',
              fontSize: '12px',
              color: 'var(--text-secondary)',
              textAlign: 'center'
            }}>
              <i className="fas fa-info-circle"></i> Uses device dialler. Configure Twilio for in-app calls.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// ==================== LEAD NOTES SECTION ====================
const LeadNotesSection = ({ leadId, notes, onUpdate }) => {
  const [newNote, setNewNote] = useState('');
  const [adding, setAdding] = useState(false);

  const addNote = async () => {
    if (!newNote.trim()) return;
    setAdding(true);
    try {
      await axios.post(`${API}/leads/${leadId}/notes`, {
        lead_id: leadId,
        content: newNote
      });
      setNewNote('');
      onUpdate();
    } catch (error) {
      alert('Failed to add note');
    } finally {
      setAdding(false);
    }
  };

  const deleteNote = async (noteId) => {
    if (!window.confirm('Delete this note?')) return;
    try {
      await axios.delete(`${API}/notes/${noteId}`);
      onUpdate();
    } catch (error) {
      alert('Failed to delete note');
    }
  };

  return (
    <div className="lead-details-info" style={{ marginBottom: '24px' }}>
      <h4><i className="fas fa-sticky-note"></i> Notes ({notes.length})</h4>
      
      <div style={{ marginBottom: '12px' }}>
        <textarea
          value={newNote}
          onChange={(e) => setNewNote(e.target.value)}
          placeholder="Add a note..."
          rows="2"
          style={{
            width: '100%',
            padding: '10px 12px',
            border: '1px solid var(--border)',
            borderRadius: '8px',
            fontSize: '13px',
            fontFamily: 'inherit',
            resize: 'vertical',
            marginBottom: '8px'
          }}
        />
        <button 
          className="btn btn-primary btn-sm" 
          onClick={addNote} 
          disabled={adding || !newNote.trim()}
          style={{ width: '100%' }}
        >
          {adding ? 'Adding...' : <><i className="fas fa-plus"></i> Add Note</>}
        </button>
      </div>

      {notes.length > 0 && (
        <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
          {notes.map((note) => (
            <div key={note.id} style={{
              padding: '10px 12px',
              background: 'var(--bg-card)',
              borderRadius: '8px',
              border: '1px solid var(--border)',
              marginBottom: '8px',
              fontSize: '13px'
            }}>
              <div style={{ marginBottom: '6px' }}>{note.content}</div>
              <div style={{ 
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                fontSize: '11px',
                color: 'var(--text-muted)'
              }}>
                <span>
                  {note.author && <strong>{note.author} · </strong>}
                  {new Date(note.created_at).toLocaleString()}
                </span>
                <button 
                  onClick={() => deleteNote(note.id)}
                  style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--error)', fontSize: '11px' }}
                >
                  <i className="fas fa-trash"></i>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

// ==================== EDIT LEAD MODAL ====================
const EditLeadModal = ({ lead, funnel, onClose, onSaved }) => {
  const [formData, setFormData] = useState({
    name: lead.name,
    email: lead.email,
    phone: lead.phone,
    funnel_stage: lead.funnel_stage,
    notes: lead.notes || '',
    tags: lead.tags?.join(', ') || ''
  });
  const [customFields, setCustomFields] = useState(
    Object.entries(lead.custom_fields || {}).map(([k, v]) => ({ key: k, value: String(v) }))
  );
  const [saving, setSaving] = useState(false);

  const addCustomField = () => {
    setCustomFields([...customFields, { key: '', value: '' }]);
  };

  const updateCustomField = (idx, field, value) => {
    const updated = [...customFields];
    updated[idx][field] = value;
    setCustomFields(updated);
  };

  const removeCustomField = (idx) => {
    setCustomFields(customFields.filter((_, i) => i !== idx));
  };

  const saveLead = async () => {
    setSaving(true);
    try {
      const customFieldsObj = {};
      customFields.forEach(cf => {
        if (cf.key.trim()) customFieldsObj[cf.key.trim()] = cf.value;
      });

      const tagsArr = formData.tags.split(',').map(t => t.trim()).filter(Boolean);

      const response = await axios.put(`${API}/leads/${lead.id}`, {
        name: formData.name,
        email: formData.email,
        phone: formData.phone,
        funnel_stage: formData.funnel_stage,
        notes: formData.notes,
        tags: tagsArr,
        custom_fields: customFieldsObj
      });
      onSaved(response.data);
    } catch (error) {
      alert('Failed to update: ' + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '700px', width: '95%', maxHeight: '90vh' }}>
        <div className="modal-header">
          <h3><i className="fas fa-edit"></i> Edit Lead</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({...formData, name: e.target.value})}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Stage</label>
              <select
                value={formData.funnel_stage}
                onChange={(e) => setFormData({...formData, funnel_stage: e.target.value})}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              >
                {funnel?.stages.map(stage => (
                  <option key={stage} value={stage}>{stage}</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Email</label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({...formData, email: e.target.value})}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Phone</label>
              <input
                type="tel"
                value={formData.phone}
                onChange={(e) => setFormData({...formData, phone: e.target.value})}
                style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
              />
            </div>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Tags (comma separated)</label>
            <input
              type="text"
              value={formData.tags}
              onChange={(e) => setFormData({...formData, tags: e.target.value})}
              placeholder="tag1, tag2, tag3"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Notes</label>
            <textarea
              value={formData.notes}
              onChange={(e) => setFormData({...formData, notes: e.target.value})}
              rows="3"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px', fontFamily: 'inherit' }}
            />
          </div>

          {/* Custom Fields */}
          <div style={{ marginBottom: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <label style={{ fontSize: '13px', fontWeight: '600' }}>Custom Fields</label>
              <button className="btn btn-ghost btn-sm" onClick={addCustomField}>
                <i className="fas fa-plus"></i> Add Field
              </button>
            </div>
            {customFields.map((cf, idx) => (
              <div key={idx} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '8px', marginBottom: '8px' }}>
                <input
                  type="text"
                  value={cf.key}
                  onChange={(e) => updateCustomField(idx, 'key', e.target.value)}
                  placeholder="Field name"
                  style={{ padding: '8px 10px', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '13px' }}
                />
                <input
                  type="text"
                  value={cf.value}
                  onChange={(e) => updateCustomField(idx, 'value', e.target.value)}
                  placeholder="Value"
                  style={{ padding: '8px 10px', border: '1px solid var(--border)', borderRadius: '6px', fontSize: '13px' }}
                />
                <button 
                  onClick={() => removeCustomField(idx)}
                  className="btn btn-ghost btn-sm"
                  style={{ color: 'var(--error)' }}
                >
                  <i className="fas fa-trash"></i>
                </button>
              </div>
            ))}
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={saveLead} disabled={saving}>
            {saving ? 'Saving...' : <><i className="fas fa-save"></i> Save Changes</>}
          </button>
        </div>
      </div>
    </div>
  );
};

// ==================== UPLOAD LEADS MODAL ====================
const UploadLeadsModal = ({ brand, funnel, onClose, onUploaded }) => {
  const [file, setFile] = useState(null);
  const [funnelStage, setFunnelStage] = useState(funnel?.stages[0] || '');
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [preview, setPreview] = useState(null);
  const [autoCreateColumns, setAutoCreateColumns] = useState(true);
  const [previewing, setPreviewing] = useState(false);

  const handleFileChange = async (e) => {
    const f = e.target.files[0];
    setFile(f);
    setPreview(null);
    setResult(null);
    
    if (!f) return;
    
    // Auto-preview
    setPreviewing(true);
    try {
      const formData = new FormData();
      formData.append('file', f);
      formData.append('brand_id', brand.id);
      
      const response = await axios.post(`${API}/leads/upload/preview`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setPreview(response.data);
    } catch (error) {
      alert('Could not preview file: ' + (error.response?.data?.detail || error.message));
    } finally {
      setPreviewing(false);
    }
  };

  const uploadFile = async () => {
    if (!file || !funnelStage) {
      alert('Please select a file and funnel stage');
      return;
    }

    setUploading(true);
    setResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('brand_id', brand.id);
      formData.append('brand_name', brand.name);
      formData.append('funnel_stage', funnelStage);
      formData.append('auto_create_columns', autoCreateColumns);

      const response = await axios.post(`${API}/leads/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setResult(response.data);
    } catch (error) {
      alert('Upload failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '700px', width: '95%', maxHeight: '90vh' }}>
        <div className="modal-header">
          <h3><i className="fas fa-file-upload"></i> Upload Leads - {brand.name}</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ 
            padding: '14px',
            background: 'oklch(from var(--info) l c h / 0.1)',
            borderRadius: '10px',
            fontSize: '13px',
            marginBottom: '20px'
          }}>
            <strong>📋 File Requirements:</strong>
            <ul style={{ marginTop: '6px', paddingLeft: '20px' }}>
              <li><strong>Required:</strong> name, email</li>
              <li><strong>Optional:</strong> phone, notes</li>
              <li><strong>Extra columns</strong> become custom fields (and can be auto-created as brand columns)</li>
              <li><strong>Formats:</strong> CSV, Excel (.xlsx, .xls)</li>
            </ul>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
              Funnel Stage *
            </label>
            <select
              value={funnelStage}
              onChange={(e) => setFunnelStage(e.target.value)}
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            >
              {funnel?.stages.map(stage => (
                <option key={stage} value={stage}>{stage}</option>
              ))}
            </select>
            <p style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
              All uploaded leads will be assigned to this stage
            </p>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>
              File *
            </label>
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileChange}
              data-testid="upload-file-input"
              style={{ 
                width: '100%', 
                padding: '20px',
                border: '2px dashed var(--border)',
                borderRadius: '10px',
                fontSize: '14px',
                cursor: 'pointer'
              }}
            />
          </div>

          {previewing && (
            <div style={{ textAlign: 'center', padding: '20px' }}>
              <div className="loading-spinner" style={{ margin: '0 auto 8px' }}></div>
              <div style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Analyzing file...</div>
            </div>
          )}

          {preview && !result && (
            <div style={{
              padding: '16px',
              background: preview.valid ? 'oklch(from var(--success) l c h / 0.08)' : 'oklch(from var(--error) l c h / 0.08)',
              borderRadius: '10px',
              fontSize: '13px',
              marginBottom: '16px',
              border: `1px solid oklch(from ${preview.valid ? 'var(--success)' : 'var(--error)'} l c h / 0.2)`
            }}>
              <div style={{ fontWeight: '700', marginBottom: '10px', fontSize: '14px' }}>
                {preview.valid ? '✅ File looks good!' : '⚠️ Required columns missing'}
              </div>
              <div style={{ marginBottom: '8px' }}>
                <strong>Total rows:</strong> {preview.total_rows}
              </div>
              <div style={{ marginBottom: '8px' }}>
                <strong>Detected fields:</strong>
                <ul style={{ paddingLeft: '20px', marginTop: '4px', fontSize: '12px' }}>
                  {preview.detected_columns.name && <li>📛 Name → <code style={{ background: 'var(--bg-card)', padding: '1px 6px', borderRadius: '4px' }}>{preview.detected_columns.name}</code></li>}
                  {preview.detected_columns.email && <li>📧 Email → <code style={{ background: 'var(--bg-card)', padding: '1px 6px', borderRadius: '4px' }}>{preview.detected_columns.email}</code></li>}
                  {preview.detected_columns.phone && <li>📞 Phone → <code style={{ background: 'var(--bg-card)', padding: '1px 6px', borderRadius: '4px' }}>{preview.detected_columns.phone}</code></li>}
                  {preview.detected_columns.notes && <li>📝 Notes → <code style={{ background: 'var(--bg-card)', padding: '1px 6px', borderRadius: '4px' }}>{preview.detected_columns.notes}</code></li>}
                </ul>
              </div>

              {preview.suggested_new_columns?.length > 0 && (
                <div style={{ 
                  marginTop: '12px', 
                  padding: '12px', 
                  background: 'var(--bg-card)', 
                  borderRadius: '8px',
                  border: '1px solid var(--border)'
                }}>
                  <div style={{ fontWeight: '700', marginBottom: '8px', fontSize: '13px' }}>
                    <i className="fas fa-magic" style={{ color: brand.color }}></i> Auto-Suggest: New Brand Columns
                  </div>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '10px' }}>
                    We detected <strong>{preview.suggested_new_columns.length}</strong> column(s) not yet in your brand schema:
                  </p>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '10px' }}>
                    {preview.suggested_new_columns.map(col => (
                      <span key={col} style={{
                        padding: '4px 10px',
                        background: `oklch(from ${brand.color} l c h / 0.15)`,
                        color: brand.color,
                        borderRadius: '12px',
                        fontSize: '12px',
                        fontWeight: '600'
                      }}>
                        {col}
                      </span>
                    ))}
                  </div>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={autoCreateColumns}
                      onChange={(e) => setAutoCreateColumns(e.target.checked)}
                      data-testid="auto-create-columns-checkbox"
                    />
                    <span><strong>Auto-create these as brand columns</strong> so they appear in the leads table</span>
                  </label>
                </div>
              )}

              {preview.extra_columns?.length > 0 && preview.suggested_new_columns?.length === 0 && (
                <div style={{ marginTop: '8px', fontSize: '12px', color: 'var(--text-muted)' }}>
                  ✓ All extra columns ({preview.extra_columns.join(', ')}) already exist as brand columns
                </div>
              )}
            </div>
          )}

          {result && (
            <div style={{
              padding: '16px',
              background: result.created > 0 ? 'oklch(from var(--success) l c h / 0.1)' : 'oklch(from var(--warning) l c h / 0.1)',
              borderRadius: '10px',
              fontSize: '13px',
              marginTop: '16px'
            }}>
              <div style={{ fontWeight: '700', marginBottom: '8px' }}>🎉 Upload Complete!</div>
              <div>✅ Created: <strong>{result.created}</strong> leads</div>
              <div>⏭️ Skipped: <strong>{result.skipped}</strong> (duplicates or invalid)</div>
              <div>📊 Total rows: <strong>{result.total_rows}</strong></div>
              {result.columns_auto_created?.length > 0 && (
                <div style={{ marginTop: '8px' }}>
                  ✨ <strong>{result.columns_auto_created.length} brand columns auto-created:</strong> {result.columns_auto_created.join(', ')}
                </div>
              )}
              {result.errors?.length > 0 && (
                <details style={{ marginTop: '8px' }}>
                  <summary style={{ cursor: 'pointer' }}>Show errors ({result.errors.length})</summary>
                  <ul style={{ marginTop: '6px', paddingLeft: '20px', fontSize: '12px' }}>
                    {result.errors.map((err, i) => <li key={i}>{err}</li>)}
                  </ul>
                </details>
              )}
            </div>
          )}
        </div>
        <div className="modal-footer">
          {result?.created > 0 ? (
            <button className="btn btn-primary" onClick={() => onUploaded()}>
              <i className="fas fa-check"></i> Done
            </button>
          ) : (
            <>
              <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
              <button 
                className="btn btn-primary" 
                onClick={uploadFile} 
                disabled={uploading || !file || (preview && !preview.valid)}
              >
                {uploading ? 'Uploading...' : <><i className="fas fa-upload"></i> Upload {preview ? `${preview.total_rows} Rows` : ''}</>}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

// ==================== USER MANAGEMENT PAGE ====================
const UserManagementPage = () => {
  const [users, setUsers] = useState([]);
  const [showAddUser, setShowAddUser] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [showPasswordModal, setShowPasswordModal] = useState(null);

  useEffect(() => {
    fetchUsers();
  }, []);

  const fetchUsers = async () => {
    try {
      const response = await axios.get(`${API}/auth/users`);
      setUsers(response.data);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    }
  };

  const deleteUser = async (userId, userName) => {
    if (!window.confirm(`Delete user "${userName}"?`)) return;
    try {
      await axios.delete(`${API}/auth/users/${userId}`);
      fetchUsers();
    } catch (error) {
      alert('Failed: ' + (error.response?.data?.detail || error.message));
    }
  };

  return (
    <div className="page active">
      <div style={{ 
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '24px'
      }}>
        <div>
          <h2 style={{ fontSize: '24px', fontWeight: '700', marginBottom: '4px' }}>User Management</h2>
          <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
            Manage users who can access the CRM
          </p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowAddUser(true)} data-testid="add-user-btn">
          <i className="fas fa-user-plus"></i> Add User
        </button>
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id}>
                <td>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{
                      width: '32px',
                      height: '32px',
                      borderRadius: '50%',
                      background: u.role === 'admin' ? 'var(--accent)' : 'var(--brand-optimaclean)',
                      color: 'white',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontWeight: '700',
                      fontSize: '12px'
                    }}>
                      {u.name.charAt(0).toUpperCase()}
                    </div>
                    <span style={{ fontWeight: '600' }}>{u.name}</span>
                  </div>
                </td>
                <td style={{ fontSize: '13px' }}>{u.email}</td>
                <td>
                  <span className={`pill pill-${u.role === 'admin' ? 'purple' : 'blue'}`}>
                    {u.role}
                  </span>
                </td>
                <td style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                  {new Date(u.created_at).toLocaleDateString()}
                </td>
                <td>
                  <div style={{ display: 'flex', gap: '6px' }}>
                    <button 
                      className="btn btn-ghost btn-sm"
                      onClick={() => setEditingUser(u)}
                      title="Edit user"
                    >
                      <i className="fas fa-edit"></i>
                    </button>
                    <button 
                      className="btn btn-ghost btn-sm"
                      onClick={() => setShowPasswordModal(u)}
                      title="Change password"
                    >
                      <i className="fas fa-key"></i>
                    </button>
                    <button 
                      className="btn btn-ghost btn-sm"
                      onClick={() => deleteUser(u.id, u.name)}
                      style={{ color: 'var(--error)' }}
                      title="Delete user"
                    >
                      <i className="fas fa-trash"></i>
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showAddUser && (
        <AddUserModal onClose={() => setShowAddUser(false)} onAdded={() => { setShowAddUser(false); fetchUsers(); }} />
      )}
      {editingUser && (
        <EditUserModal user={editingUser} onClose={() => setEditingUser(null)} onSaved={() => { setEditingUser(null); fetchUsers(); }} />
      )}
      {showPasswordModal && (
        <ChangePasswordModal user={showPasswordModal} onClose={() => setShowPasswordModal(null)} />
      )}
    </div>
  );
};

const AddUserModal = ({ onClose, onAdded }) => {
  const [formData, setFormData] = useState({ name: '', email: '', password: '', role: 'user' });
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    if (!formData.name || !formData.email || !formData.password) return alert('Fill all fields');
    setSaving(true);
    try {
      await axios.post(`${API}/auth/users`, formData);
      onAdded();
    } catch (error) {
      alert('Failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '500px', width: '95%' }}>
        <div className="modal-header">
          <h3><i className="fas fa-user-plus"></i> Add New User</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              data-testid="new-user-name"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Email</label>
            <input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              data-testid="new-user-email"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Password</label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
              data-testid="new-user-password"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Role</label>
            <select
              value={formData.role}
              onChange={(e) => setFormData({...formData, role: e.target.value})}
              data-testid="new-user-role"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            >
              <option value="user">User</option>
              <option value="admin">Admin</option>
            </select>
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={submit} disabled={saving} data-testid="save-user-btn">
            {saving ? 'Saving...' : 'Create User'}
          </button>
        </div>
      </div>
    </div>
  );
};

const EditUserModal = ({ user, onClose, onSaved }) => {
  const [formData, setFormData] = useState({ name: user.name, email: user.email, role: user.role });
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    setSaving(true);
    try {
      await axios.put(`${API}/auth/users/${user.id}`, formData);
      onSaved();
    } catch (error) {
      alert('Failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '500px', width: '95%' }}>
        <div className="modal-header">
          <h3><i className="fas fa-user-edit"></i> Edit User</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Email</label>
            <input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>Role</label>
            <select
              value={formData.role}
              onChange={(e) => setFormData({...formData, role: e.target.value})}
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            >
              <option value="user">User</option>
              <option value="admin">Admin</option>
            </select>
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={submit} disabled={saving}>
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>
    </div>
  );
};

const ChangePasswordModal = ({ user, onClose }) => {
  const [password, setPassword] = useState('');
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    if (password.length < 6) return alert('Password must be at least 6 characters');
    setSaving(true);
    try {
      await axios.post(`${API}/auth/users/${user.id}/change-password`, { new_password: password });
      alert('Password updated successfully');
      onClose();
    } catch (error) {
      alert('Failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" style={{ display: 'flex' }}>
      <div className="modal-content" style={{ maxWidth: '500px', width: '95%' }}>
        <div className="modal-header">
          <h3><i className="fas fa-key"></i> Change Password for {user.name}</h3>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>
        <div className="modal-body">
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '13px', fontWeight: '600' }}>New Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              style={{ width: '100%', padding: '10px 12px', border: '1px solid var(--border)', borderRadius: '8px', fontSize: '14px' }}
            />
          </div>
        </div>
        <div className="modal-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={submit} disabled={saving}>
            {saving ? 'Updating...' : 'Update Password'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default App;
