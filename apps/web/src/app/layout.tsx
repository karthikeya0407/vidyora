import type { Metadata, Viewport } from "next";
import { Anek_Devanagari, Anek_Latin, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";

const latin = Anek_Latin({ subsets: ["latin"], axes: ["wdth"], variable: "--font-anek-latin" });
const devanagari = Anek_Devanagari({ subsets: ["devanagari"], variable: "--font-anek-devanagari" });
const mono = IBM_Plex_Mono({ subsets: ["latin"], weight: "400", variable: "--font-plex-mono" });

export const metadata: Metadata = {
  title: "VIDYORA: Learn. Build. Evolve.",
  description: "Every student has a dream. Every dream deserves a roadmap.",
  // WAITING FOR ARTWORK: an empty icon, so browsers stop asking for one that does not exist.
  icons: { icon: "data:," },
};

export const viewport: Viewport = { themeColor: "#ffffff" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${latin.variable} ${devanagari.variable} ${mono.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
