import React from 'react';

const GlassCard = ({ children, className = '', ...props }) => {
  return (
    <div
      className={`bg-gradient-to-br from-white/10 to-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10 shadow-2xl hover:border-white/20 transition-all ${className}`}
      {...props}
    >
      {children}
    </div>
  );
};

export default GlassCard;