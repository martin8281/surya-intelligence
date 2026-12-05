export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surya: {
          bg: "#FFFFFF",
          surface: "#F7F9FC",
          ink: "#14213D",
          muted: "#64748B",
          blue: "#2563EB",
          teal: "#0D9488",
          success: "#16A34A",
          warn: "#F59E0B",
          critical: "#DC2626",
          border: "#E5EAF1",
        },
      },
    },
  },
  plugins: [],
};
