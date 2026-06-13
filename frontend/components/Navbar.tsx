"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import ThemeToggle from "./ThemeToggle";

export default function Navbar() {
  const pathname = usePathname();

  const navLinks = [
    { name: "Home", href: "/" },
    { name: "WC 2026", href: "/wc" },
    { name: "Predictions", href: "/predictions" },
    { name: "Third Place", href: "/third-place" },
    { name: "Matches", href: "/matches" },
    { name: "All Teams", href: "/all-teams" },
  ];

  return (
    <nav style={{ 
      backgroundColor: '#0d1117', 
      borderBottom: '1px solid #1f2937',
      position: 'sticky', 
      top: 0, 
      zIndex: 50 
    }}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center">
            <Link href="/" className="flex-shrink-0 flex items-center gap-2">
              <img src="/favicon.svg" alt="GoalOracle logo" width={26} height={26} style={{marginRight: '6px'}} />
              <span className="text-[#f9fafb] font-bold text-xl tracking-tight">GoalOracle</span>
            </Link>
            <div className="hidden md:block">
              <div className="ml-10 flex items-baseline space-x-6 h-16">
                {navLinks.map((link) => {
                  const isActive = pathname === link.href;
                  return (
                    <Link
                      key={link.name}
                      href={link.href}
                      className="px-1 h-full flex items-center text-sm font-medium transition-colors"
                      style={isActive 
                        ? { borderBottom: '2px solid #10b981', color: '#f9fafb' } 
                        : { borderBottom: '2px solid transparent', color: '#9ca3af' }
                      }
                    >
                      {link.name}
                    </Link>
                  );
                })}
              </div>
            </div>
          </div>
          {/* Right side — theme toggle */}
          <div className="flex items-center">
            <ThemeToggle />
          </div>
        </div>
      </div>
    </nav>
  );
}
