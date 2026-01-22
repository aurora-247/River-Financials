import { useState, useEffect } from 'react'
import api from '../api/axios'
import './Dashboard.css'

function Dashboard() {
  const [stats, setStats] = useState({
    totalWallets: 0,
    activeWallets: 0,
    pendingTransactions: 0,
    seenTransactions: 0,
    resolvedTransactions: 0,
  })
  const [loading, setLoading] = useState(true)
  const [scanning, setScanning] = useState(false)
  const [scanResult, setScanResult] = useState(null)

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const [walletsRes, transactionsRes] = await Promise.all([
        api.get('/wallets/?active_only=false'),
        api.get('/transactions/?limit=1000'),
      ])

      const wallets = walletsRes.data
      const transactions = transactionsRes.data

      setStats({
        totalWallets: wallets.length,
        activeWallets: wallets.filter(w => w.is_active).length,
        pendingTransactions: transactions.filter(t => t.status === 'pending').length,
        seenTransactions: transactions.filter(t => t.status === 'seen').length,
        resolvedTransactions: transactions.filter(t => t.status === 'resolved').length,
      })
    } catch (err) {
      console.error('Failed to fetch stats:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleScanAll = async () => {
    setScanning(true)
    setScanResult(null)

    try {
      const response = await api.post('/transactions/scan-all?include_trc20=true')
      setScanResult(response.data)
      
      if (response.data.total_new_transactions > 0) {
        // Show success message with option to view
        const viewNow = confirm(
          `Scanned ${response.data.wallets_scanned} wallet${response.data.wallets_scanned !== 1 ? 's' : ''} and found ${response.data.total_new_transactions} new transfer${response.data.total_new_transactions !== 1 ? 's' : ''}!\n\nWould you like to view them now?`
        )
        if (viewNow) {
          window.location.href = '/transactions'
        }
      }
      
      fetchStats()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to scan wallets')
    } finally {
      setScanning(false)
    }
  }

  if (loading) {
    return <div className="loading">Loading dashboard...</div>
  }

  return (
    <div className="container">
      <div className="dashboard-header">
        <h1>Dashboard</h1>
        <button 
          onClick={handleScanAll} 
          className="btn btn-primary"
          disabled={scanning || stats.activeWallets === 0}
        >
          {scanning ? 'Scanning...' : '🔄 Scan All Wallets'}
        </button>
      </div>

      {scanResult && (
        <div className="alert alert-success">
          Scanned {scanResult.wallets_scanned} wallet{scanResult.wallets_scanned !== 1 ? 's' : ''} and found {scanResult.total_new_transactions} new transfer{scanResult.total_new_transactions !== 1 ? 's' : ''}
        </div>
      )}

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon">💼</div>
          <div className="stat-content">
            <h3>{stats.totalWallets}</h3>
            <p>Total Wallets</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">✅</div>
          <div className="stat-content">
            <h3>{stats.activeWallets}</h3>
            <p>Active Wallets</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">⏳</div>
          <div className="stat-content">
            <h3>{stats.pendingTransactions}</h3>
            <p>Pending</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">👁️</div>
          <div className="stat-content">
            <h3>{stats.seenTransactions}</h3>
            <p>Seen</p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">✔️</div>
          <div className="stat-content">
            <h3>{stats.resolvedTransactions}</h3>
            <p>Resolved</p>
          </div>
        </div>
      </div>

      <div className="card">
        <h2>Quick Actions</h2>
        <div className="quick-actions">
          <a href="/wallets" className="action-link">
            <div className="action-icon">➕</div>
            <div>
              <h3>Add Wallet</h3>
              <p>Register a new Tron wallet to monitor</p>
            </div>
          </a>
          <a href="/transactions" className="action-link">
            <div className="action-icon">📋</div>
            <div>
              <h3>View Transfers</h3>
              <p>Review and manage transfer transactions</p>
            </div>
          </a>
        </div>
      </div>
    </div>
  )
}

export default Dashboard
