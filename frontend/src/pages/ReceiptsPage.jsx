import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import toast from 'react-hot-toast';

const ReceiptsPage = () => {
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchReceipts();
  }, []);

  const fetchReceipts = async () => {
    try {
      const response = await api.get('/voting/my_receipts/');
      setReceipts(response.data);
    } catch (error) {
      toast.error('Failed to load receipts');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0A0E27] text-white">
        Loading receipts...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold"> My Vote Receipts</h1>
            <p className="text-gray-400">Blockchain-verified receipts for all your votes</p>
          </div>
          <Link to="/dashboard" className="text-gray-400 hover:text-white">
            ← Back to Dashboard
          </Link>
        </div>

        {receipts.length === 0 ? (
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-12 text-center border border-white/10">
            <div className="text-6xl mb-4">📭</div>
            <h3 className="text-xl font-semibold mb-2">No Receipts Yet</h3>
            <p className="text-gray-400">You haven't voted in any elections yet.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {receipts.map((receipt) => (
              <div key={receipt.id} className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="font-semibold">{receipt.election_title}</h3>
                    <p className="text-sm text-gray-400">Voted for: {receipt.candidate_name}</p>
                  </div>
                  <span className="px-3 py-1 bg-green-500/20 text-green-400 rounded-full text-xs">
                    ✅ Verified
                  </span>
                </div>
                <div className="mt-4 bg-black/30 rounded-lg p-4 font-mono text-xs text-gray-300">
                  <p><span className="text-gray-500">Receipt ID:</span> {receipt.receipt_id}</p>
                  <p><span className="text-gray-500">Transaction Hash:</span> <span className="text-[#00D9FF] break-all">{receipt.transaction_hash}</span></p>
                  <p><span className="text-gray-500">Block Hash:</span> <span className="text-[#00FF88] break-all">{receipt.block_hash}</span></p>
                  <p><span className="text-gray-500">Date:</span> {new Date(receipt.created_at).toLocaleString()}</p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ReceiptsPage;