import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';

const DashboardPage = () => {
  const { user, logout } = useAuth();
  const [elections, setElections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({});

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [electionsRes, statsRes] = await Promise.all([
        api.get('/elections/active/'),
        api.get('/dashboard/stats/'),
      ]);
      setElections(electionsRes.data);
      setStats(statsRes.data);
    } catch (error) {
      toast.error('Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: { staggerChildren: 0.1 }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0 }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold">👋 Welcome, {user?.username || 'Student'}</h1>
            <p className="text-gray-400">Dashboard • Blockchain Voting System</p>
          </div>
          <div className="flex items-center gap-4">
            <Link to="/change-password" className="text-[#00D9FF] hover:underline">
              🔑 Change Password
            </Link>
            <Link 
              to="/candidate-application" 
              className="px-4 py-2 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg text-sm font-semibold hover:opacity-90 transition"
              >
                📝 Apply as Candidate
            </Link>
            <Link to="/receipts" className="text-[#00D9FF] hover:underline">📜 My Receipts</Link>
            <button onClick={logout} className="px-4 py-2 bg-red-500/20 text-red-400 rounded-lg hover:bg-red-500/30">
              Logout
            </button>
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10">
            <div className="text-2xl font-bold text-[#00D9FF]">{stats.total_elections || 0}</div>
            <div className="text-gray-400 text-sm">Total Elections</div>
          </div>
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10">
            <div className="text-2xl font-bold text-[#00FF88]">{stats.active_elections || 0}</div>
            <div className="text-gray-400 text-sm">Active Elections</div>
          </div>
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10">
            <div className="text-2xl font-bold text-[#FFB600]">{stats.total_candidates || 0}</div>
            <div className="text-gray-400 text-sm">Total Candidates</div>
          </div>
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10">
            <div className="text-2xl font-bold text-[#FF006E]">{stats.has_voted ? '✅' : '⏳'}</div>
            <div className="text-gray-400 text-sm">{stats.has_voted ? 'Voted' : 'Not Voted'}</div>
          </div>
        </div>

        {/* Elections List */}
        <h2 className="text-2xl font-bold mb-4">📋 Active Elections</h2>
        {loading ? (
          <div className="text-center py-12">Loading elections...</div>
        ) : elections.length === 0 ? (
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-12 text-center border border-white/10">
            <div className="text-6xl mb-4">🗳️</div>
            <h3 className="text-xl font-semibold mb-2">No Active Elections</h3>
            <p className="text-gray-400">There are no active elections at the moment.</p>
          </div>
        ) : (
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
          >
            {elections.map((election) => (
              <motion.div
                key={election.id}
                variants={itemVariants}
                className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10 hover:border-[#00D9FF]/50 transition-all"
              >
                <h3 className="text-xl font-semibold">{election.title}</h3>
                <p className="text-gray-400 text-sm mt-1">{election.election_type}</p>
                {election.house && (
                  <p className="text-[#00D9FF] text-sm">🏠 {election.house}</p>
                )}
                <div className="mt-4 flex justify-between items-center">
                  <span className="text-sm text-gray-400">
                    {new Date(election.start_date).toLocaleDateString()}
                  </span>
                  <Link
                    to={`/vote/${election.id}`}
                    className="px-4 py-2 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg text-sm font-semibold hover:opacity-90 transition"
                  >
                    Vote Now
                  </Link>
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}

        {/* Results Section */}
        <h2 className="text-2xl font-bold mt-12 mb-4">📊 Latest Results</h2>
        <Link
          to="/results"
          className="inline-block px-6 py-3 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold hover:opacity-90 transition"
        >
          View All Results →
        </Link>
      </div>
    </div>
  );
};

export default DashboardPage;