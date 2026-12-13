import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ReviewRadar: what Lahore says about your restaurant",
  description: "Free AI agent that reads your restaurant's reviews across the live web (Olostep + Gemini) and tells you what to fix first.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full font-sans">{children}</body>
    </html>
  );
}
