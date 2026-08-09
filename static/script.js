// arquivo: static/script.js

// Atualiza as estatísticas a cada 2 segundos
async function atualizarEstatisticas() {
    try {
        const res = await fetch('/api/estatisticas');
        const data = await res.json();
        
        document.getElementById('totalGeral').innerText = data.total_geral;
        
        const lista = document.getElementById('listaCategorias');
        lista.innerHTML = '';
        
        const entradas = Object.entries(data.por_categoria);
        if (entradas.length === 0) {
            lista.innerHTML = '<li class="stat-item">Nenhum resíduo registrado ainda.</li>';
        } else {
            entradas.forEach(([cat, qtd]) => {
                const li = document.createElement('li');
                li.className = 'stat-item';
                li.innerHTML = `<span>${cat}</span><span class="stat-count">${qtd}</span>`;
                lista.appendChild(li);
            });
        }
    } catch (err) {
        console.error("Erro ao buscar estatísticas:", err);
    }
}

// Inicia o intervalo assim que o arquivo é carregado
setInterval(atualizarEstatisticas, 2000);
atualizarEstatisticas();