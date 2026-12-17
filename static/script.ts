import type { Statistics, InferenceState } from '../src/types.js';

function element(id: string): HTMLElement {
    const value = document.getElementById(id);
    if (!value) throw new Error(`Elemento não encontrado: ${id}`);
    return value;
}

// Atualiza o dashboard e envia configurações para o servidor Node.js.

const intervaloEstatisticas = 2000;

async function atualizarEstatisticas() {
    try {
        // Busca apenas os dados; o video continua no endpoint MJPEG.
        const res = await fetch('/api/estatisticas');
        const data: Statistics = await res.json();
        
        // Atualiza o indicador principal do dashboard.
        element('totalGeral').innerText = String(data.total_geral);
        
        // Recria a lista para refletir as contagens mais recentes.
        const lista = element('listaCategorias');
        lista.innerHTML = '';
        
        const entradas = Object.entries(data.por_categoria);
        
        if (entradas.length === 0) {
            lista.innerHTML = '<li class="stat-item">Nenhum resíduo registrado ainda.</li>';
        } else {
            // textContent evita interpretar nomes de categorias como HTML.
            entradas.forEach(([categoria, quantidade]) => {
                const li = document.createElement('li');
                li.className = 'stat-item';
                li.dataset.category = categoria;
                const label = document.createElement('span');
                label.className = 'stat-name';
                const dot = document.createElement('span');
                dot.className = 'stat-dot';
                dot.setAttribute('aria-hidden', 'true');
                const nome = document.createElement('span');
                nome.textContent = categoria;
                label.append(dot, nome);
                const total = document.createElement('span');
                total.className = 'stat-count';
                total.textContent = String(quantidade);
                li.append(label, total);
                lista.appendChild(li);
            });
        }
    } catch (err) {
        console.error("Erro ao buscar estatísticas:", err);
    }
}

// Faz a primeira consulta imediatamente e repete a cada dois segundos.
setInterval(atualizarEstatisticas, intervaloEstatisticas);
atualizarEstatisticas();

const controleConfianca = (() => {
    const controle = element('confianca');
    if (!(controle instanceof HTMLInputElement)) throw new Error('Controle de confiança inválido.');
    return controle;
})();
const valorConfianca = element('valorConfianca');
controleConfianca.addEventListener('input', () => {
    valorConfianca.textContent = `${controleConfianca.value}%`;
});
controleConfianca.addEventListener('change', async () => {
    try {
        const response = await fetch('/api/set_confianca', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ confianca: Number(controleConfianca.value) / 100 }),
        });
        if (!response.ok) throw new Error('Não foi possível atualizar a confiança.');
    } catch (error) { element('mensagemSistema').textContent = (error instanceof Error ? error.message : String(error)); }
});

async function atualizarStatus() {
    try {
        const response = await fetch('/api/status');
        if (!response.ok) throw new Error('Servidor indisponível.');
        const data: { status: InferenceState; mensagem: string; confianca: number } = await response.json();
        const labels = { rodando: 'Ao vivo', iniciando: 'Iniciando câmera', parado: 'Parado', erro: 'Indisponível' };
        const status = element('statusSistema');
        status.dataset.state = data.status;
        status.textContent = labels[data.status] || data.status;
        element('mensagemSistema').textContent = data.mensagem || '';
        if (document.activeElement !== controleConfianca) {
            controleConfianca.value = String(Math.round(data.confianca * 100));
            valorConfianca.textContent = `${controleConfianca.value}%`;
        }
    } catch (error) {
        const status = element('statusSistema');
        status.dataset.state = 'erro';
        status.textContent = 'Desconectado';
        element('mensagemSistema').textContent = (error instanceof Error ? error.message : String(error));
    }
}
setInterval(atualizarStatus, 2000);
atualizarStatus();
