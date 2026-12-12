// The build prepends INSTALLER, WHEEL_BASE64 and WHEEL_PATH to this module.
const help = `AndyCraft — контекст проекта для ИИ-агентов.

Проверьте установщик перед запуском.
https://andycraft.andyforge.com/install

Для установки откройте каталог проекта и выполните в Bash
curl -fsSL https://andycraft.andyforge.com/install | bash

Чтобы снова открыть меню, выполните andycraft.
`;

async function installerChecksum() {
  const bytes = new TextEncoder().encode(INSTALLER);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export default {
  async fetch(request) {
    const head = request.method === "HEAD";
    const text = (body, status = 200, headers = {}) =>
      new Response(head ? null : body, {
        status,
        headers: {
          "Content-Type": "text/plain; charset=utf-8",
          "Cache-Control": "no-store",
          "X-Content-Type-Options": "nosniff",
          ...headers,
        },
      });

    if (request.method !== "GET" && !head) {
      return text("Method not allowed\n", 405, { Allow: "GET, HEAD" });
    }

    switch (new URL(request.url).pathname) {
      case "/":
        return text(help);
      case "/install":
        return text(INSTALLER);
      case "/install.sha256":
        return text(head ? null : `${await installerChecksum()}  install\n`);
      case WHEEL_PATH:
        return new Response(
          head ? null : Uint8Array.from(atob(WHEEL_BASE64), (char) => char.charCodeAt(0)),
          {
            headers: {
              "Content-Type": "application/octet-stream",
              "Cache-Control": "public, max-age=31536000, immutable",
              "X-Content-Type-Options": "nosniff",
            },
          },
        );
      default:
        return text("Not found\n", 404);
    }
  },
};
