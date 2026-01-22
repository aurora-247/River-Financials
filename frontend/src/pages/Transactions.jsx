import { useState, useEffect } from 'react'
import api from '../api/axios'

function Transactions() {
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')
  const [showSeenModal, setShowSeenModal] = useState(false)
  const [showResolvedModal, setShowResolvedModal] = useState(false)
  const [selectedTx, setSelectedTx] = useState(null)
  const [tradingAccount, setTradingAccount] = useState('')
  const [comment, setComment] = useState('')

  useEffect(() => {
    fetchTransactions()
  }, [filter])

  const fetchTransactions = async () => {
    try {
      const params = filter !== 'all' ? `?status=${filter}` : ''
      const response = await api.get(`/transactions/${params}`)
      setTransactions(response.data)
    } catch (err) {
      console.error('Failed to fetch transactions:', err)
    } finally {
      setLoading(false)
    }
  }

  const openSeenModal = (tx) => {
    setSelectedTx(tx)
    setTradingAccount('')
    setComment('')
    setShowSeenModal(true)
  }

  const openResolvedModal = (tx) => {
    setSelectedTx(tx)
    setComment('')
    setShowResolvedModal(true)
  }

  const handleMarkSeen = async (e) => {
    e.preventDefault()
    try {
      await api.patch(`/transactions/${selectedTx.id}/mark-seen`, {
        trading_account_number: tradingAccount,
        comment: comment
      })
      setShowSeenModal(false)
      fetchTransactions()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to mark as seen')
    }
  }

  const handleMarkResolved = async (e) => {
    e.preventDefault()
    try {
      await api.patch(`/transactions/${selectedTx.id}/mark-resolved`, {
        comment: comment
      })
      setShowResolvedModal(false)
      fetchTransactions()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to mark as resolved')
    }
  }

  const formatAmount = (amount, token) => {
    if (!amount || amount === '0') return '0'
    const num = parseFloat(amount)
    
    // TRX has 6 decimals (sun units)
    if (token === 'TRX') {
      return (num / 1000000).toFixed(2)
    }
    
    // USDT and most TRC20 tokens have 6 decimals
    if (token === 'USDT' || token === 'USDC') {
      return (num / 1000000).toFixed(2)
    }
    
    // For other tokens, try to detect if it needs decimal conversion
    // If the number is very large (> 1000000), assume it needs 6 decimal conversion
    if (num > 1000000) {
      return (num / 1000000).toFixed(2)
    }
    
    return num.toLocaleString()
  }

  if (loading) return <div className="loading">Loading transactions...</div>

  return (
    <div className="container">
      <div className="dashboard-header">
        <h1>Transfers</h1>
        <div>
          <select 
            value={filter} 
            onChange={(e) => setFilter(e.target.value)}
            style={{ padding: '10px', borderRadius: '6px', border: '1px solid #ddd' }}
          >
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="seen">Seen</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>
      </div>

      {transactions.length === 0 ? (
        <div className="empty-state">
          <h3>No transfers found</h3>
          <p>Scan your wallets to fetch transfer transactions</p>
        </div>
      ) : (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Date</th>
                <th>From</th>
                <th>To</th>
                <th>Amount</th>
                <th>Token</th>
                <th>Trading Account</th>
                <th>Status</th>
                <th>MT5 Status</th>
                <th>Seen By</th>
                <th>Resolved By</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((tx) => (
                <tr key={tx.id}>
                  <td>{new Date(tx.timestamp).toLocaleString()}</td>
                  <td style={{ fontFamily: 'monospace', fontSize: '12px' }}>
                    {tx.from_address?.slice(0, 8)}...
                  </td>
                  <td style={{ fontFamily: 'monospace', fontSize: '12px' }}>
                    {tx.to_address?.slice(0, 8)}...
                  </td>
                  <td>{formatAmount(tx.amount, tx.token)}</td>
                  <td><strong>{tx.token}</strong></td>
                  <td>{tx.trading_account_number || '-'}</td>
                  <td>
                    <span className={`badge badge-${tx.status}`}>
                      {tx.status.toUpperCase()}
                    </span>
                  </td>
                  <td>
                    {tx.mt5_sent === true && (
                      <span className="badge badge-resolved" title="Successfully sent to MT5">
                        ✓ Sent
                      </span>
                    )}
                    {tx.mt5_sent === false && tx.mt5_error && (
                      <span className="badge badge-pending" title={tx.mt5_error}>
                        ✗ Failed
                      </span>
                    )}
                    {!tx.mt5_sent && !tx.mt5_error && '-'}
                  </td>
                  <td>{tx.seen_by?.username || '-'}</td>
                  <td>{tx.resolved_by?.username || '-'}</td>
                  <td>
                    {tx.status === 'pending' && (
                      <button
                        onClick={() => openSeenModal(tx)}
                        className="btn btn-primary"
                        style={{ marginRight: '8px' }}
                      >
                        👁️ Mark Seen
                      </button>
                    )}
                    {tx.status === 'seen' && (
                      <button
                        onClick={() => openResolvedModal(tx)}
                        className="btn btn-success"
                      >
                        ✔️ Resolve
                      </button>
                    )}
                    {tx.status === 'resolved' && (
                      <span style={{ color: '#27ae60' }}>✓ Done</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Mark as Seen Modal */}
      {showSeenModal && (
        <div className="modal-overlay" onClick={() => setShowSeenModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <h2>Mark Transaction as Seen</h2>
            <form onSubmit={handleMarkSeen}>
              <div className="form-group">
                <label>Trading Account Number *</label>
                <input
                  type="text"
                  value={tradingAccount}
                  onChange={(e) => setTradingAccount(e.target.value)}
                  placeholder="Enter trading account number"
                  required
                />
              </div>
              <div className="form-group">
                <label>Comment</label>
                <textarea
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  placeholder="Add a comment (optional)"
                  rows="3"
                  style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid #ddd' }}
                />
              </div>
              <div style={{ display: 'flex', gap: '10px', marginTop: '20px' }}>
                <button type="submit" className="btn btn-primary">Mark as Seen</button>
                <button type="button" onClick={() => setShowSeenModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Mark as Resolved Modal */}
      {showResolvedModal && (
        <div className="modal-overlay" onClick={() => setShowResolvedModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <h2>Mark Transaction as Resolved</h2>
            <form onSubmit={handleMarkResolved}>
              <div className="form-group">
                <label>Comment (Optional)</label>
                <textarea
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  placeholder="Add resolution notes"
                  rows="3"
                  style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid #ddd' }}
                />
              </div>
              <div style={{ display: 'flex', gap: '10px', marginTop: '20px' }}>
                <button type="submit" className="btn btn-success">Mark as Resolved</button>
                <button type="button" onClick={() => setShowResolvedModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default Transactions
