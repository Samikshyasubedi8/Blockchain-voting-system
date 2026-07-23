import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';

const ResultsPage = () => {
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedElection, setSelectedElection] = useState(null);

  useEffect(() => {
    fetchResults();
  }, []);

  const fetchResults = async () => {
    try {
      const response = await api.get('/results/published/');
      setResults(response.data);
    } catch (error) {
      toast.error('Failed to load results');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0A0E27] text-white">
        Loading results...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold">📊 Election Results</h1>
            <p className="text-gray-400">Published results from completed elections</p>
          </div>
          <Link to="/dashboard" className="text-gray-400 hover:text-white">
            ← Back to Dashboard
          </Link>
        </div>

        {results.length === 0 ? (
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-12 text-center border border-white/10">
            <div className="text-6xl mb-4">📭</div>
            <h3 className="text-xl font-semibold mb-2">No Results Available</h3>
            <p className="text-gray-400">Results will appear here once elections are completed.</p>
          </div>
        ) : (
          results.map((result, index) => (
            <motion.div
              key={result.election_id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10 mb-6 hover:border-[#00D9FF]/30 transition-all"
            >
              <div className="flex justify-between items-center mb-4">
                <div>
                  <h2 className="text-xl font-bold">{result.title}</h2>
                  <p className="text-gray-400">
                    {result.election_type} 
                    {result.house && ` • 🏠 ${result.house}`}
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-sm text-gray-400">Total Votes: {result.total_votes}</span>
                  {result.winner && (
                    <p className="text-[#00FF88] font-semibold">
                      🏆 Winner: {result.winner.name}
                    </p>
                  )}
                </div>
              </div>

              {/* Progress bars */}
              <div className="space-y-3">
                {result.candidates.map((candidate, idx) => {
                  const isWinner = idx === 0 && result.winner?.name === candidate.name;
                  return (
                    <div key={candidate.candidate_id} className="flex items-center gap-4">
                      <div className="w-32 text-sm text-gray-400 truncate">
                        {candidate.name}
                      </div>
                      <div className="flex-1 bg-white/10 rounded-full h-4 overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: `${candidate.percentage}%` }}
                          transition={{ duration: 1, delay: idx * 0.1 }}
                          className={`h-full rounded-full ${
                            isWinner ? 'bg-gradient-to-r from-[#00FF88] to-[#00D9FF]' : 'bg-[#00D9FF]/60'
                          }`}
                        />
                      </div>
                      <div className="w-24 text-right">
                        <span className="text-sm font-semibold">{candidate.votes}</span>
                        <span className="text-xs text-gray-400 ml-1">({candidate.percentage}%)</span>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-3 text-xs text-gray-500">
                Published: {new Date(result.published_at).toLocaleString()}
              </div>
            </motion.div>
          ))
        )}
      </div>
    </div>
  );
};

export default ResultsPage;