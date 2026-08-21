// Atualiza o dashboard e envia configuracoes para o servidor Flask.

const intervaloEstatisticas = 2000;

async function atualizarEstatisticas() {
    try {
        // Busca apenas os dados; o video continua no endpoint MJPEG.
        const res = await fetch('/api/estatisticas');
        const data = await res.json();
        
        // Atualiza o indicador principal do dashboard.
        document.getElementById('totalGeral').innerText = data.total_geral;
        
        // Recria a lista para refletir as contagens mais recentes.
        const lista = document.getElementById('listaCategorias');
        lista.innerHTML = '';
        
        const entradas = Object.entries(data.por_categoria);
        
        if (entradas.length === 0) {
            lista.innerHTML = '<li class="stat-item">Nenhum resíduo registrado ainda.</li>';
        } else {
            // textContent evita interpretar nomes de categorias como HTML.
            entradas.forEach(([categoria, quantidade]) => {
                const li = document.createElement('li');
                li.className = 'stat-item';
                const nome = document.createElement('span');
                nome.textContent = categoria;
                const total = document.createElement('span');
                total.className = 'stat-count';
                total.textContent = quantidade;
                li.append(nome, total);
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