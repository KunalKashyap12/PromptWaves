import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Signal in the Noise — Autonomous Research Desk",
  description:
    "Citation-verified, manipulation-resistant Indian equity research desk. Educational, paper trading only.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-full flex flex-col bg-[#fafafa] text-[#111111]">
        {children}
        <footer className="mt-auto border-t border-neutral-200 bg-white px-6 py-4 text-center text-xs font-normal tracking-wide text-neutral-500">
          Educational, paper trading only. Not investment advice.
        </footer>
      </body>
    </html>
  );
}
