import React from 'react';

function MobileNav({ menuItems, activeTab, setActiveTab }) {
  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-slate-900/95 backdrop-blur-lg border-t border-slate-700 z-50">
      <div className="flex justify-around items-center py-2 px-1 max-w-lg mx-auto">
        {menuItems.map(({ id, icon: Icon, label }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`flex flex-col items-center justify-center py-1.5 px-2 rounded-xl transition-all duration-200 min-w-12 ${
              activeTab === id
                ? 'text-blue-400 bg-blue-500/20'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Icon size={18} strokeWidth={activeTab === id ? 2.5 : 2} />
            <span className="text-[10px] mt-0.5 font-medium">{label}</span>
          </button>
        ))}
      </div>
    </nav>
  );
}

export default MobileNav;
