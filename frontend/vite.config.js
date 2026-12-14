import tailwind from "@tailwindcss/vite";
const proxy = { "/api": "http://127.0.0.1:8765" };
export default {
  plugins: [tailwind()],
  server: { proxy },
  preview: {
    proxy,
    allowedHosts: process.env.PREVIEW_HOST ? [process.env.PREVIEW_HOST] : [],
  },
};
