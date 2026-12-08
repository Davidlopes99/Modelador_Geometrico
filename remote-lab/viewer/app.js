import RFB from "/core/rfb.js";

const pt = new URLSearchParams(location.search).get("lang") === "pt";
const words = (en, ptBr) => pt ? ptBr : en;
const byId = id => document.getElementById(id);
const start = byId("start");
const full = byId("fullscreen");
const exportButton = byId("export");
const end = byId("end");
const status = byId("status");
const display = byId("display");
let token;
let connection;
let expiration;

if (pt) {
    document.documentElement.lang = "pt-BR";
    document.title = "Modelador Geométrico · Python e OpenGL";
    byId("title").textContent = "Modelador Geométrico";
    byId("guide").textContent = "Desenhe um contorno fechado arrastando segmento por segmento. Defina o raio pelo primeiro ícone da barra. Use o segundo para exportar.";
    start.textContent = "Iniciar sessão";
    full.textContent = "Tela cheia";
    exportButton.textContent = "Baixar JSON";
    end.textContent = "Encerrar sessão";
    status.textContent = "A janela original do Qt abre aqui.";
    display.setAttribute("aria-label", "Aplicação desktop do Modelador");
    byId("about").textContent = "A aplicação acadêmica roda em Python, PyQt5 e OpenGL no Linux. Cada sessão começa com um modelo novo e dura até três minutos.";
    document.querySelector('a[href="/notices/novnc"]').textContent = "Licenças do noVNC";
    document.querySelector('a[href="https://packages.debian.org/bookworm/novnc"]').textContent = "Código-fonte do noVNC";
}

function authenticated(path, method = "GET") {
    return fetch(path, { method, headers: { Authorization: "Bearer " + token } });
}

function clearSession(message) {
    clearTimeout(expiration);
    token = undefined;
    const previous = connection;
    connection = undefined;
    previous?.disconnect();
    display.replaceChildren();
    start.disabled = false;
    exportButton.disabled = true;
    end.disabled = true;
    status.textContent = message;
}

async function endSession(message) {
    if (!token) return;
    try {
        await authenticated("/session/end", "POST");
    } finally {
        clearSession(message);
    }
}

start.addEventListener("click", async () => {
    start.disabled = true;
    status.textContent = words("Starting Qt and OpenGL…", "Iniciando Qt e OpenGL…");
    try {
        const admission = await fetch("/session/start", { method: "POST" });
        if (admission.status === 409) {
            clearSession(words("Another session is open. Try again shortly.", "Há uma sessão em uso. Tente novamente em instantes."));
            return;
        }
        if (!admission.ok) throw new Error("Could not start");
        const session = await admission.json();
        token = session.token;
        const url = new URL("/display", location.href);
        url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
        connection = new RFB(display, url.href, { wsProtocols: ["binary", "modeler." + token] });
        connection.scaleViewport = true;
        connection.clipViewport = false;
        end.disabled = false;
        connection.addEventListener("connect", () => {
            exportButton.disabled = false;
            status.textContent = words("Session connected.", "Sessão conectada.");
            display.focus();
        });
        connection.addEventListener("disconnect", () => {
            endSession(words("Session ended.", "Sessão encerrada.")).catch(() => {});
        });
        expiration = setTimeout(() => {
            endSession(words("Session time expired.", "Tempo da sessão esgotado.")).catch(() => {});
        }, session.seconds * 1000);
    } catch {
        if (token) {
            await endSession(words("The application could not start.", "Não foi possível iniciar a aplicação."));
        } else {
            clearSession(words("The application could not start.", "Não foi possível iniciar a aplicação."));
        }
    }
});

end.addEventListener("click", () => endSession(words("Session ended.", "Sessão encerrada.")).catch(() => {}));
full.addEventListener("click", async () => {
    try {
        if (document.fullscreenElement) await document.exitFullscreen();
        else await byId("workspace").requestFullscreen();
    } catch {
        status.textContent = words("Full screen is unavailable in this browser.", "Tela cheia indisponível neste navegador.");
    }
});
exportButton.addEventListener("click", async () => {
    try {
        const result = await authenticated("/session/export");
        if (!result.ok) {
            status.textContent = words("Generate a mesh and use the export icon in Qt first.", "Gere uma malha e use primeiro o ícone de exportação do Qt.");
            return;
        }
        const url = URL.createObjectURL(await result.blob());
        const download = document.createElement("a");
        download.href = url;
        download.download = "malha.json";
        download.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
        status.textContent = words("The file could not be downloaded.", "Não foi possível baixar o arquivo.");
    }
});
