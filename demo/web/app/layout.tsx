import type { Metadata, Viewport } from "next";
// The fonts are served from here, no CDN: Inter for the words, Space Grotesk for the numbers.
import "@fontsource-variable/inter";
import "@fontsource-variable/space-grotesk";
import "leaflet/dist/leaflet.css";
import "./globals.css";

export const metadata: Metadata = {
  description:
    "The demo of dpc-radar: the open radar data of the Italian Civil Protection on a map. Click anywhere to read the rain.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0a0e13", colorScheme: "dark" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
