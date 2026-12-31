import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AMER Engineering Intelligence",
  description:
    "A local-first engineering workspace: verified formula engine, document analysis, cited retrieval and persistent project memory. Built by Amer Karim.",
  applicationName: "AMER Engineering Intelligence",
  authors: [{ name: "Amer Karim" }],
  keywords: [
    "engineering intelligence",
    "verified formulas",
    "retrieval augmented generation",
    "Microsoft ecosystem",
    "engineering workspace",
  ],
  openGraph: {
    title: "AMER Engineering Intelligence",
    description:
      "Verified engineering calculations, document analysis and cited retrieval in one local-first workspace.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#08070b",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-obsidian font-sans antialiased">
        <a href="#main" className="skip-link">
          Skip to content
        </a>
        {children}
      </body>
    </html>
  );
}
