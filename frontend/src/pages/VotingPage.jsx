import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';

const VotingPage = () => {
  const { electionId } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [election, setElection] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [loading, setLoading] = useState(true);
  const [voting, setVoting] = useState(false);
  const [voted, setVoted] = useState(false);
  const [receipt, setReceipt] = useState(null);

  useEffect(() => {
    fetchData();
  }, [electionId]);

  const fetchData = async () => {
    try {
      const [electionRes, candidatesRes] = await Promise.all([
        api.get(`/elections/${electionId}/`),
        api.get(`/elections/${electionId}/candidates/`),
      ]);
      setElection(electionRes.data);
      setCandidates(candidatesRes.data);
      // Check if user already voted
      const voteStatus = await api.get(`/elections/${electionId}/status/`);
      setVoted(voteStatus.data.has_voted);
    } catch (error) {
      toast.error('Failed to load election');
    } finally {
      setLoading(false);
    }
  };

  const handleVote = async () => {
    if (!selectedCandidate) {
      toast.error('Please select a candidate');
      return;
    }

    if (!confirm('Are you sure you want to cast your vote? This action cannot be undone!')) {
      return;
    }

    setVoting(true);
    try {
      const response = await api.post(`/elections/${electionId}/vote/`, {
        candidate_id: selectedCandidate,
      });
      setReceipt(response.data.receipt);
      setVoted(true);
      toast.success('✅ Vote cast successfully!');
    } catch (error) {
      toast.error(error.response?.data?.error || 'Failed to cast vote');
    } finally {
      setVoting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0A0E27] text-white">
        Loading election...
      </div>
    );
  }

  if (voted) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
        <div className="max-w-2xl mx-auto">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white/5 backdrop-blur-xl rounded-2xl p-8 border border-green-500/30 text-center"
          >
            <div className="text-6xl mb-4">🎉</div>
            <h2 className="text-2xl font-bold text-green-400">Vote Confirmed!</h2>
            <p className="text-gray-400 mt-2">Your vote has been recorded on the blockchain.</p>

            {receipt && (
              <div className="mt-6 bg-white/5 rounded-xl p-4 text-left font-mono text-sm">
                <p><span className="text-gray-400">Receipt ID:</span> {receipt.receipt_id}</p>
                <p><span className="text-gray-400">Transaction Hash:</span> <span className="text-[#00D9FF] text-xs break-all">{receipt.transaction_hash}</span></p>
                <p><span className="text-gray-400">Block Hash:</span> <span className="text-[#00FF88] text-xs break-all">{receipt.block_hash}</span></p>
              </div>
            )}

            <button
              onClick={() => navigate('/dashboard')}
              className="mt-6 px-6 py-3 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold hover:opacity-90 transition"
            >
              Back to Dashboard
            </button>
          </motion.div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center gap-4 mb-8">
          <button onClick={() => navigate('/dashboard')} className="text-gray-400 hover:text-white">
            ← Back
          </button>
          <div>
            <h1 className="text-3xl font-bold">{election?.title}</h1>
            <p className="text-gray-400">{election?.election_type}</p>
          </div>
        </div>

        <p className="text-gray-400 mb-6">Select your candidate and cast your vote securely on the blockchain.</p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {candidates.map((candidate) => (
            <motion.div
              key={candidate.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className={`bg-white/5 backdrop-blur-xl rounded-xl p-6 border cursor-pointer transition-all ${
                selectedCandidate === candidate.id
                  ? 'border-[#00D9FF] shadow-[0_0_30px_rgba(0,217,255,0.2)]'
                  : 'border-white/10 hover:border-white/30'
              }`}
              onClick={() => setSelectedCandidate(candidate.id)}
            >
              <div className="flex items-center gap-4">
                <div className="w-16 h-16 rounded-full bg-gradient-to-r from-[#00D9FF] to-[#FF006E] flex items-center justify-center text-2xl font-bold">
                  {candidate.name.charAt(0)}
                </div>
                <div>
                  <h3 className="font-semibold text-lg">{candidate.name}</h3>
                  <p className="text-gray-400 text-sm">{candidate.house || 'School-wide'}</p>
                </div>
              </div>
              <p className="text-sm text-gray-300 mt-2">{candidate.manifesto?.substring(0, 100)}...</p>
              <p className="text-[#00D9FF] text-sm mt-2">"{candidate.slogan}"</p>
            </motion.div>
          ))}
        </div>

        <div className="mt-8 flex justify-center">
          <button
            onClick={handleVote}
            disabled={voting || !selectedCandidate}
            className="px-8 py-3 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold text-lg hover:opacity-90 transition disabled:opacity-50"
          >
            {voting ? 'Casting Vote...' : '🗳️ Confirm Vote'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default VotingPage;