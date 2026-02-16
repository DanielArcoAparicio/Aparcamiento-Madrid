import { useState, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

export function Sidebar({ children }: Props) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div
      className={`absolute top-0 left-0 h-full z-[1000] transition-all duration-300 ${
        collapsed ? "w-0" : "w-[360px]"
      }`}
    >
      {/* Toggle button */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className={`absolute top-3 z-10 w-8 h-8 bg-white rounded-full flex items-center justify-center hover:bg-gray-50 transition-all ${
          collapsed
            ? "left-3 shadow-md"
            : "-right-4 shadow-md"
        }`}
        style={{ boxShadow: "0 1px 4px rgba(0,0,0,0.3)" }}
      >
        <svg
          className={`w-4 h-4 text-gray-600 transition-transform ${
            collapsed ? "rotate-180" : ""
          }`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M15 19l-7-7 7-7"
          />
        </svg>
      </button>

      {/* Content */}
      <div
        className={`h-full bg-white overflow-y-auto shadow-[2px_0_8px_rgba(0,0,0,0.1)] ${
          collapsed ? "hidden" : "block"
        }`}
      >
        {/* Header */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-gray-100">
          <div className="w-9 h-9 bg-blue-600 rounded-lg flex items-center justify-center shadow-sm">
            <span className="text-white font-bold text-sm">M</span>
          </div>
          <div>
            <h1 className="text-[15px] font-semibold text-gray-900">MuxedRoutes</h1>
            <p className="text-[11px] text-gray-500">
              Aparcamiento Madrid
            </p>
          </div>
        </div>

        <div className="p-4 space-y-4">
          {children}
        </div>
      </div>
    </div>
  );
}
