import type { Metadata, Viewport } from "next";
import { Anek_Devanagari, Anek_Latin, Anek_Telugu } from "next/font/google";
import "./globals.css";

const latin = Anek_Latin({ subsets: ["latin"], axes: ["wdth"], variable: "--font-anek-latin" });
const telugu = Anek_Telugu({ subsets: ["telugu"], variable: "--font-anek-telugu" });
const devanagari = Anek_Devanagari({ subsets: ["devanagari"], variable: "--font-anek-devanagari" });

export const metadata: Metadata = {
  title: "VIDYORA: Learn. Build. Evolve.",
  description: "Every student has a dream. Every dream deserves a roadmap.",
};

export const viewport: Viewport = { themeColor: "#031716" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${latin.variable} ${telugu.variable} ${devanagari.variable} antialiased`}>
      <body>{children}</body>
    </html>
  );
}
