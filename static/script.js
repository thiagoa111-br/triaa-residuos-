// arquivo: static/script.js

// --- PARTE 1: Atualiza as estatísticas a cada 2 segundos ---
async function atualizarEstatisticas() {
    try {
        const res = await fetch('/api/estatisticas');
        const data = await res.json();
        
        // Atualiza o contador total na tela
        document.getElementById('totalGeral').innerText = data.total_geral;
        
        // Limpa e recria a lista de categorias
        const lista = document.getElementById('listaCategorias');
        lista.innerHTML = '';
        
        const entradas = Object.entries(data.por_categoria);
        
        if (entradas.length === 0) {
            lista.innerHTML = '<li class="stat-item">Nenhum resíduo registrado ainda.</li>';
        } else {
            // Padronizado: usa 'categoria' e 'quantidade' para manter o padrão do projeto
            entradas.forEach(([categoria, quantidade]) => {
                const li = document.createElement('li');
                li.className = 'stat-item';
                li.innerHTML = `<span>${categoria}</span><span class="stat-count">${quantidade}</span>`;
                lista.appendChild(li);
            });
        }
    } catch (err) {
        console.error("Erro ao buscar estatísticas:", err);
    }
}

// Inicia a atualização automática
setInterval(atualizarEstatisticas, 2000);
atualizarEstatisticas();


// --- PARTE 2: Controle da Barra de Confiança da IA ---
const slider = document.getElementById('confiancaSlider');
const valorTexto = document.getElementById('valorConfianca');

if (slider) {
    slider.addEventListener('input', async function() {
        // 1. Atualiza a porcentagem exibida na tela
        valorTexto.innerText = this.value + '%';
        
        // 2. Converte a porcentagem para decimal (ex: 50 vira 0.5)
        const valorDecimal = this.value / 100;

        // 3. Envia o novo valor para o servidor Python
        try {
            await fetch('/api/set_confianca', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ confianca: valorDecimal })
            });
        } catch (err) {
            console.error("Erro ao enviar nova confiança:", err);
        }
    });
}