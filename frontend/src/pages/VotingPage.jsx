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
  const [loading, setLoading] = useState(true);
  const [voting, setVoting] = useState(false);
  const [voted, setVoted] = useState(false);
  const [receipt, setReceipt] = useState(null);
  const [hasVoted, setHasVoted] = useState(false);

  useEffect(() => {
    fetchData();
    checkVoteStatus();
  }, [electionId]);

  const fetchData = async () => {
    try {
      const electionRes = await api.get(`/elections/${electionId}/`);
      setElection(electionRes.data);

      const candidatesRes = await api.get(`/elections/${electionId}/approved_candidates/`);
      setCandidates(candidatesRes.data);
    } catch (error) {
      toast.error('Failed to load election data');
    } finally {
      setLoading(false);
    }
  };

  const checkVoteStatus = async () => {
    try {
      const response = await api.get(`/voting/check_vote_status/?election_id=${electionId}`);
      setHasVoted(response.data.has_voted);
    } catch (error) {
      setHasVoted(false);
    }
  };

  // const handleVote = async (candidateId) => {
  //   if (!confirm('⚠️ Are you sure you want to cast your vote for this candidate? This action cannot be undone!')) {
  //     return;
  //   }

  //   setVoting(true);
  //   try {
  //     const response = await api.post('/voting/cast_vote/', {
  //       election_id: electionId,
  //       candidate_id: candidateId,
  //     });
  //     setReceipt(response.data.receipt);
  //     setVoted(true);
  //     toast.success('✅ Vote cast successfully!');
  //   } catch (error) {
  //     toast.error(error.response?.data?.error || 'Failed to cast vote');
  //   } finally {
  //     setVoting(false);
  //   }
  // };

  // if (loading) {
  //   return (
  //     <div className="min-h-screen flex items-center justify-center bg-[#0A0E27] text-white">
  //       <div className="text-center">
  //         <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#00D9FF] mx-auto mb-4"></div>
  //         <p>Loading election...</p>
  //       </div>
  //     </div>
  //   );
  // }

  // if (hasVoted || voted) {
  //   return (
  //     <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
  //       <div className="max-w-2xl mx-auto">
  //         <motion.div
  //           initial={{ opacity: 0, scale: 0.9 }}
  //           animate={{ opacity: 1, scale: 1 }}
  //           className="bg-white/5 backdrop-blur-xl rounded-2xl p-8 border border-green-500/30 text-center"
  //         >
  //           <div className="text-6xl mb-4">🎉</div>
  //           <h2 className="text-2xl font-bold text-green-400">Vote Confirmed!</h2>
  //           <p className="text-gray-400 mt-2">Your vote has been recorded on the blockchain.</p>

  //           {receipt && (
  //             <div className="mt-6 bg-black/30 rounded-xl p-4 text-left font-mono text-sm">
  //               <p><span className="text-gray-400">Receipt ID:</span> {receipt.receipt_id}</p>
  //               <p><span className="text-gray-400">Transaction Hash:</span> <span className="text-[#00D9FF] text-xs break-all">{receipt.transaction_hash}</span></p>
  //               <p><span className="text-gray-400">Block Hash:</span> <span className="text-[#00FF88] text-xs break-all">{receipt.block_hash}</span></p>
  //               <p><span className="text-gray-400">Timestamp:</span> {new Date().toLocaleString()}</p>
  //             </div>
  //           )}

  //           <button
  //             onClick={() => navigate('/receipts')}
  //             className="mt-4 px-6 py-2 bg-[#00D9FF]/20 text-[#00D9FF] rounded-lg font-semibold hover:bg-[#00D9FF]/30 transition mr-3"
  //           >
  //             View My Receipts
  //           </button>
  //           <button
  //             onClick={() => navigate('/dashboard')}
  //             className="mt-4 px-6 py-2 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold hover:opacity-90 transition"
  //           >
  //             Back to Dashboard
  //           </button>
  //         </motion.div>
  //       </div>
  //     </div>
  //   );
  // }
const handleVote = async (candidateId) => {
  if (!confirm('⚠️ Are you sure you want to cast your vote? This action cannot be undone!')) {
    return;
  }

  setVoting(true);
  try {
    const voteData = {
      election_id: electionId,
      candidate_id: candidateId,
    };
    console.log('📤 Sending vote data:', voteData); // Debug
    
    const response = await api.post('/voting/cast_vote/', voteData);
    console.log('✅ Vote response:', response.data);
    
    setReceipt(response.data.receipt);
    setVoted(true);
    toast.success('✅ Vote cast successfully!');
  } catch (error) {
    console.error('❌ Vote error:', error);
    console.error('📄 Error response:', error.response?.data);
    toast.error(error.response?.data?.error || 'Failed to cast vote');
  } finally {
    setVoting(false);
  }
};


  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center gap-4 mb-8">
          <button onClick={() => navigate('/dashboard')} className="text-gray-400 hover:text-white">
            ← Back to Dashboard
          </button>
          <div>
            <h1 className="text-3xl font-bold">{election?.title}</h1>
            <p className="text-gray-400">{election?.election_type}</p>
          </div>
        </div>

        {/* Candidates Grid */}
        {candidates.length === 0 ? (
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-12 text-center border border-white/10">
            <div className="text-6xl mb-4">📭</div>
            <h3 className="text-xl font-semibold mb-2">No Candidates Available</h3>
            <p className="text-gray-400">There are no approved candidates for this election yet.</p>
          </div>
        ) : (
          <>
            <p className="text-gray-400 mb-6">Select a candidate below and cast your vote securely on the blockchain.</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {candidates.map((candidate, index) => (
                <motion.div
                  key={candidate.id}
                  initial={{ opacity: 0, y: 30 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="bg-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10 hover:border-[#00D9FF]/50 transition-all hover:shadow-[0_0_30px_rgba(0,217,255,0.1)]"
                >
                  {/* Candidate Avatar */}
                  <div className="flex items-center gap-4 mb-4">
                    <div className="w-20 h-20 rounded-full bg-gradient-to-r from-[#00D9FF] to-[#FF006E] flex items-center justify-center text-3xl font-bold flex-shrink-0">
                      {candidate.student_name?.charAt(0) || 'C'}
                    </div>
                    <div>
                      <h3 className="text-xl font-semibold">{candidate.student_name}</h3>
                      <p className="text-[#00D9FF] text-sm">{candidate.position_label}</p>
                      {candidate.house && (
                        <span className="inline-block mt-1 px-3 py-1 bg-[#00D9FF]/10 text-[#00D9FF] text-xs rounded-full">
                          🏠 {candidate.house}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Manifesto */}
                  {candidate.manifesto && (
                    <div className="mb-4">
                      <p className="text-sm text-gray-300 leading-relaxed">
                        {candidate.manifesto}
                      </p>
                    </div>
                  )}

                  {/* Slogan */}
                  {candidate.campaign_slogan && (
                    <div className="mb-4 p-3 bg-[#00D9FF]/5 border border-[#00D9FF]/10 rounded-lg">
                      <p className="text-[#00D9FF] text-sm italic">"{candidate.campaign_slogan}"</p>
                    </div>
                  )}

                  {/* Vote Button */}
                  <button
                    onClick={() => handleVote(candidate.id)}
                    disabled={voting}
                    className="w-full py-3 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold hover:opacity-90 transition disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {voting ? '⏳ Processing...' : '🗳️ Cast Your Vote'}
                  </button>

                  <p className="text-xs text-gray-500 text-center mt-2">
                    Your vote is secure and recorded on the blockchain
                  </p>
                </motion.div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default VotingPage;