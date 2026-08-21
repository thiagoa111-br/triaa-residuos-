"""Camada de persistencia das deteccoes do TRIIA usando SQLite."""

# SQLite e suficiente para o prototipo porque nao exige um servidor separado.
import sqlite3
# Importa a biblioteca para pegar a data e hora atuais do computador
from datetime import datetime

# O caminho e relativo ao diretorio em que a aplicacao e executada.
DB_NAME = "residuos.db"

def init_db():
    """Cria a tabela principal caso ela ainda nao exista."""
    # Abre uma conexão com o arquivo do banco de dados (se não existir, ele cria o arquivo)
    conn = sqlite3.connect(DB_NAME)
    # Cria um 'cursor', que é o objeto usado para executar os comandos SQL
    cursor = conn.cursor()
    
    # Executa o comando SQL para criar a tabela 'deteccoes', caso ela não exista
    # id: Número único de cada registro (cresce automaticamente)
    # categoria: O nome do objeto reconhecido (ex: cup, cell phone)
    # confianca: A porcentagem de certeza da IA
    # data_hora: Quando o objeto foi visto
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS deteccoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoria TEXT NOT NULL,
            confianca REAL NOT NULL,
            data_hora TEXT NOT NULL
        )
    ''')
    # Salva as alterações e fecha a conexão com o banco
    conn.commit()
    conn.close()

def registrar_deteccao(categoria, confianca):
    """Salva uma deteccao com categoria, confianca e horario da captura."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Pega o momento exato de agora e formata como Ano-Mês-Dia Hora:Min:Seg
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Insere uma nova linha na tabela com os dados que vieram da IA
    cursor.execute('''
        INSERT INTO deteccoes (categoria, confianca, data_hora)
        VALUES (?, ?, ?)
    ''', (categoria, float(confianca), agora))
    
    conn.commit()
    conn.close()

def obter_estatisticas():
    """Retorna o total geral e a contagem agrupada por categoria."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Comando SQL para agrupar e contar quantas vezes cada categoria apareceu
    cursor.execute('''
        SELECT categoria, COUNT(*) as total 
        FROM deteccoes 
        GROUP BY categoria
    ''')
    # Pega todos os resultados dessa busca
    linhas = cursor.fetchall()
    
    # Comando SQL para contar o total geral de registros no sistema
    cursor.execute('SELECT COUNT(*) FROM deteccoes')
    total_geral = cursor.fetchone()[0]
    
    conn.close()
    
    # Transforma o resultado das categorias num formato de "dicionário" fácil de ler no JavaScript
    por_categoria = {row[0]: row[1] for row in linhas}
    
    # Retorna o total geral e a lista de categorias
    return {
        "total_geral": total_geral,
        "por_categoria": por_categoria
    }

def obter_historico():
    """Retorna as deteccoes da mais recente para a mais antiga."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Seleciona as colunas correspondentes (puxando 'categoria') e ordena da mais recente para a mais antiga
    cursor.execute('''
        SELECT id, categoria, confianca, data_hora 
        FROM deteccoes 
        ORDER BY data_hora DESC
    ''')
    linhas = cursor.fetchall()
    conn.close()
    return linhas

# Se esse arquivo for executado diretamente, ele inicializa o banco de dados
if __name__ == "__main__":
    init_db()
    print("Banco de dados SQLite inicializado com sucesso!")