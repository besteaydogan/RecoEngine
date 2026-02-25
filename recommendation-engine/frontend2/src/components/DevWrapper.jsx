import React from 'react';

const DevWrapper = ({ name, children }) => {
  return (
    <div className="relative border border-dashed border-[#7bb89f] p-4 rounded-xl mb-4 hover:bg-white/50 transition-colors">
      <span className="absolute -top-3 left-4 bg-[#7bb89f] text-white text-xs px-2 py-1 rounded shadow-sm z-10">
        {`<${name} />`}
      </span>
      {children}
    </div>
  );
};

export default DevWrapper;