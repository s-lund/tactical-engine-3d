import type { Metadata } from "next";
import { Alegreya_SC, Alegreya_Sans, Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const alegreyaSC = Alegreya_SC({
  variable: "--font-display",
  subsets: ["latin"],
  weight: ["700", "800"],
});

const alegreyaSans = Alegreya_Sans({
  variable: "--font-ui",
  subsets: ["latin"],
  weight: ["400", "500", "700"],
});

export const metadata: Metadata = {
  title: "Tactical Engine — Isometric Visualizer",
  description: "Isometric tactical visualizer for the player-team sandbox",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} ${alegreyaSC.variable} ${alegreyaSans.variable} h-full antialiased`}
    >
      <body className="m-0 h-full overflow-hidden bg-zinc-950 text-zinc-100">
        {children}
      </body>
    </html>
  );
}
