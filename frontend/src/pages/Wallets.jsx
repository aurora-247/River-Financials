import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/axios'

function Wallets() {
  const [wallets, setWallets] = useState([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [address, setAddress] = useState('')
  const [label, setLabel] = useState('')
  const [scanning, setScanning] = useState({})
  const navigate = useNavigate()

  useEffect(() => {
    fetchWallets()
  }, [])

  const fetchWallets = async () => {
    try {
      const response = await api.get('/wallets/?active_only=false')
      setWallets(response.data)
    } catch (err) {
      console.error('Failed to fetch wallets:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    try {
      await api.post('/wallets/', { address, label })
      setAddress('')
      setLabel('')
      setShowForm(false)
      fetchWallets()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add wallet')
    }
  }

  const handleToggleActive = async (walletId, currentStatus) => {
    try {
      await api.patch(`/wallets/${walletId}`, { is_active: !currentStatus })
      fetchWallets()
    } catch (err) {
      alert('Failed to update wallet')
    }
  }

  const handleDelete = async (walletId) => {
    if (!confirm('Are you sure you want to delete this wallet?')) return
    
    try {
      await api.delete(`/wallets/${walletId}`)
      fetchWallets()
    } catch (err) {
      alert('Failed to delete wallet')
    }
  }

  const handleScan = async (walletId) => {
    setScanning({ ...scanning, [walletId]: true })
    try {
      const response = await api.post(`/transactions/scan/${walletId}?include_trc20=true`)
      const count = response.data.length
      
      if (count > 0) {
        const viewTransactions = confirm(`Found ${count} new transfer${count !== 1 ? 's' : ''}!\n\nWould you like to view them now?`)
        if (viewTransactions) {
          navigate('/transactions')
        }
      } else {
        alert('No new transfers found')
      }
      
      fetchWallets()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to scan wallet')
    } finally {
      setScanning({ ...scanning, [walletId]: false })
    }
  }

  if (loading) return <div className="loading">Loading wallets...</div>

  return (
    <div className="container">
      <div className="dashboard-header">
        <h1>Wallets</h1>
        <button onClick={() => setShowForm(!showForm)} className="btn btn-primary">
          {showForm ? 'Cancel' : '➕ Add Wallet'}
        </button>
      </div>

      {showForm && (
        <div className="card">
          <h2>Add New Wallet</h2>
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label>Wallet Address *</label>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="TYourTronWalletAddress"
                required
              />
            </div>
            <div className="form-group">
              <label>Label (Optional)</label>
              <input
                type="text"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                placeholder="My Main Wallet"
              />
            </div>
            <button type="submit" className="btn btn-primary">Add Wallet</button>
          </form>
        </div>
      )}

      {wallets.length === 0 ? (
        <div className="empty-state">
          <h3>No wallets yet</h3>
          <p>Add your first Tron wallet to start monitoring transactions</p>
        </div>
      ) : (
        <div className="card">
          <table className="table">
            <thead>
              <tr>
                <th>Label</th>
                <th>Address</th>
                <th>Status</th>
                <th>Last Scanned</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {wallets.map((wallet) => (
                <tr key={wallet.id}>
                  <td>{wallet.label || '-'}</td>
                  <td style={{ fontFamily: 'monospace', fontSize: '12px' }}>
                    {wallet.address.slice(0, 10)}...{wallet.address.slice(-8)}
                  </td>
                  <td>
                    <span className={`badge ${wallet.is_active ? 'badge-resolved' : 'badge-pending'}`}>
                      {wallet.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td>
                    {wallet.last_scanned_at 
                      ? new Date(wallet.last_scanned_at).toLocaleString()
                      : 'Never'}
                  </td>
                  <td>
                    <button
                      onClick={() => handleScan(wallet.id)}
                      className="btn btn-primary"
                      style={{ marginRight: '8px' }}
                      disabled={scanning[wallet.id] || !wallet.is_active}
                    >
                      {scanning[wallet.id] ? '...' : '🔄'}
                    </button>
                    <button
                      onClick={() => handleToggleActive(wallet.id, wallet.is_active)}
                      className="btn btn-secondary"
                      style={{ marginRight: '8px' }}
                    >
                      {wallet.is_active ? '⏸️' : '▶️'}
                    </button>
                    <button
                      onClick={() => handleDelete(wallet.id)}
                      className="btn btn-danger"
                    >
                      🗑️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export default Wallets
