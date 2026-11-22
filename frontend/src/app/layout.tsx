import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Life Line: Smart Disaster Response & Resource Allocation System',
  description: 'AI-powered, offline-first emergency platform linking citizens, rescuers, hospitals, volunteers and authorities.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-slate-900 text-slate-100 min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
