import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../services/api';
import { motion } from 'framer-motion';
import toast from 'react-hot-toast';

const CandidateApplicationPage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [positions, setPositions] = useState([]);
  const [loadingPositions, setLoadingPositions] = useState(true);
  const [formData, setFormData] = useState({
    position: '',
    house_id: '',
    manifesto: '',
    campaign_slogan: '',
    profile_photo: null,
  });
  const [studentInfo, setStudentInfo] = useState(null);

  useEffect(() => {
    fetchAvailablePositions();
  }, []);

  const fetchAvailablePositions = async () => {
    try {
      const response = await api.get('/candidates/available_positions/');
      console.log('📊 API Response:', response.data);
      setPositions(response.data.positions || []);
      setStudentInfo(response.data.student);
    } catch (error) {
      console.error('❌ Error:', error);
      toast.error('Failed to load available positions');
    } finally {
      setLoadingPositions(false);
    }
  };

  // ========== FIXED handleChange ==========
  const handleChange = (e) => {
    const { name, value } = e.target;
    
    // Update the form data for the field that changed
    setFormData(prev => ({ ...prev, [name]: value }));
    
    // Auto-select house when position is selected
    if (name === 'position') {
      // Use find() instead of filter() to get a single object
      const selectedPos = positions.find(p => p.value === value);
      
      console.log('📍 Selected position:', selectedPos);
      
      // Check if position exists
      if (!selectedPos) {
        toast.error('Invalid position selected');
        setFormData(prev => ({ ...prev, position: '', house_id: '' }));
        return;
      }
      
      // Check availability
      if (!selectedPos.is_available) {
        toast.error(`❌ ${selectedPos.label} is not available. ${selectedPos.reason || 'Please select another position.'}`);
        setFormData(prev => ({ ...prev, position: '', house_id: '' }));
        return;
      }
      
      // Set house_id if the position has one
      if (selectedPos.house_id) {
        console.log('🏠 Setting house_id to:', selectedPos.house_id);
        setFormData(prev => ({ 
          ...prev, 
          house_id: selectedPos.house_id 
        }));
      } else {
        setFormData(prev => ({ 
          ...prev, 
          house_id: '' 
        }));
      }
    }
  };
  // ========================================

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setFormData({ ...formData, profile_photo: file });
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    console.log('📝 Submitting:', formData);
    
    if (!formData.position) {
      toast.error('Please select a position');
      return;
    }

    if (!formData.manifesto || formData.manifesto.length < 50) {
      toast.error('Manifesto must be at least 50 characters');
      return;
    }

    if (!formData.campaign_slogan || formData.campaign_slogan.length < 5) {
      toast.error('Campaign slogan is required');
      return;
    }

    setLoading(true);
    const submitData = new FormData();
    submitData.append('position', formData.position);
    if (formData.house_id) {
      submitData.append('house_id', formData.house_id);
    }
    submitData.append('manifesto', formData.manifesto);
    submitData.append('campaign_slogan', formData.campaign_slogan);
    if (formData.profile_photo) {
      submitData.append('profile_photo', formData.profile_photo);
    }

    try {
      const response = await api.post('/candidates/apply/', submitData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      toast.success('✅ Candidate application submitted!');
      navigate('/dashboard');
    } catch (error) {
      console.error('❌ Submission error:', error);
      toast.error(error.response?.data?.error || 'Application failed');
    } finally {
      setLoading(false);
    }
  };

  if (loadingPositions) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0A0E27] text-white">
        Loading available positions...
      </div>
    );
  }

  const availablePositions = positions.filter(p => p.is_available);
  const unavailablePositions = positions.filter(p => !p.is_available);

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0A0E27] via-[#1a1f3a] to-[#2a1f3a] text-white p-6">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center gap-4 mb-8">
          <Link to="/dashboard" className="text-gray-400 hover:text-white">
            ← Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold">📝 Apply as Candidate</h1>
        </div>

        {studentInfo && (
          <div className="bg-white/5 backdrop-blur-xl rounded-xl p-4 mb-6 border border-white/10">
            <p><strong>Student:</strong> {studentInfo.name}</p>
            <p><strong>House:</strong> {studentInfo.house}</p>
            <p><strong>Class:</strong> {studentInfo.class}</p>
          </div>
        )}

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-white/5 backdrop-blur-xl rounded-2xl p-8 border border-white/10"
        >
          {availablePositions.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-[#00FF88] mb-3">✅ Available Positions</h3>
              <div className="space-y-2">
                {availablePositions.map((pos, index) => (
                  <div key={index} className="bg-green-500/10 border border-green-500/30 rounded-lg p-3 flex justify-between items-center">
                    <div>
                      <span className="font-medium">{pos.label}</span>
                      <span className="text-sm text-gray-400 ml-2">{pos.description}</span>
                      {pos.house_name && (
                        <span className="text-xs text-[#00D9FF] ml-2">🏠 {pos.house_name}</span>
                      )}
                    </div>
                    <span className="text-xs text-green-400">Available</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {unavailablePositions.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold text-red-400 mb-3">🔒 Unavailable Positions</h3>
              <div className="space-y-2">
                {unavailablePositions.map((pos, index) => (
                  <div key={index} className="bg-red-500/10 border border-red-500/30 rounded-lg p-3 flex justify-between items-center opacity-60">
                    <div>
                      <span className="font-medium">{pos.label}</span>
                      <span className="text-sm text-gray-400 ml-2">{pos.description}</span>
                    </div>
                    <span className="text-xs text-red-400">{pos.reason}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {availablePositions.length === 0 && (
            <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-6 text-center mb-6">
              <p className="text-yellow-400">⚠️ No positions available for you at this time.</p>
              <p className="text-gray-400 text-sm mt-1">All positions may be filled or you may not be eligible.</p>
            </div>
          )}

          {availablePositions.length > 0 && (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                  Select Position
                </label>
                <select
                  name="position"
                  value={formData.position}
                  onChange={handleChange}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-lg focus:outline-none focus:border-[#00D9FF] text-white"
                  required
                >
                  <option value="" className="bg-[#0A0E27] text-white">Choose a position...</option>
                  {availablePositions.map((pos, index) => (
                    <option key={index} value={pos.value} className="bg-[#0A0E27] text-white">
                      {pos.label} {pos.house_name ? `(${pos.house_name})` : ''}
                    </option>
                  ))}
                </select>
                {formData.position && (
                  <p className="text-sm text-gray-400 mt-1">
                    {positions.find(p => p.value === formData.position)?.description}
                  </p>
                )}
              </div>

              <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                  Campaign Slogan
                </label>
                <input
                  type="text"
                  name="campaign_slogan"
                  value={formData.campaign_slogan}
                  onChange={handleChange}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-lg focus:outline-none focus:border-[#00D9FF] text-white"
                  placeholder="e.g., 'Vote for a better future!'"
                  maxLength={200}
                  required
                />
              </div>

              <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                  Manifesto
                </label>
                <textarea
                  name="manifesto"
                  value={formData.manifesto}
                  onChange={handleChange}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-lg focus:outline-none focus:border-[#00D9FF] text-white"
                  placeholder="Describe your vision, goals, and promises..."
                  rows={6}
                  required
                />
                <p className="text-sm text-gray-400 mt-1">
                  {formData.manifesto.length} characters (minimum 50)
                </p>
              </div>

              <div>
                <label className="block text-gray-300 text-sm font-medium mb-2">
                  Profile Photo (Optional)
                </label>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleFileChange}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-lg focus:outline-none focus:border-[#00D9FF] text-white"
                />
                <p className="text-sm text-gray-400 mt-1">Upload a photo to appear on your candidate profile</p>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 bg-gradient-to-r from-[#00D9FF] to-[#FF006E] rounded-lg font-semibold hover:opacity-90 transition disabled:opacity-50"
              >
                {loading ? 'Submitting...' : 'Submit Application'}
              </button>
            </form>
          )}
        </motion.div>
      </div>
    </div>
  );
};

export default CandidateApplicationPage;