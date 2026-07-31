import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";


export default defineConfig({
  plugins: [react()],
  resolve: {
    dedupe: ["react", "react-dom", "zod"],
  },
  server: {
    host: true,
    port: Number.parseInt(process.env.PORT ?? "5173", 10),
  },
});
