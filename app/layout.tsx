import type { Metadata } from "next"
import "./globals.css"

export const metadata: Metadata = {
  title: "ChronicleGuard | Multimodal Recall Integrity Lab",
  description:
    "A live research workbench for testing how post-event reports influence multimodal agent recall.",
  openGraph: {
    title: "ChronicleGuard",
    description:
      "Inspect original evidence, later reports, belief updates, and recall routing in one replayable timeline.",
    type: "website",
  },
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
