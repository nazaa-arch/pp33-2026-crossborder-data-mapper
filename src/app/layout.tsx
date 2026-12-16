import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PP 33/2026 Cross-Border Data & Processor Mapper",
  description:
    "Map third-party LLM/API endpoints for cross-border personal data transfers and track Indonesia PP 33/2026 compliance ahead of 16 January 2027.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
