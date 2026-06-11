from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Chave secreta obrigatória para criptografar as sessões do usuário
app.secret_key = 'chave_secreta_ajustar_depois'

bd_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'escola',
    'database': 'help_desk'
}

def obter_conexao():
    """Função utilitária para reduzir repetição de código de conexão."""
    return mysql.connector.connect(**bd_config)

# ==========================================
# 0. TELA INICIAL (HOME)
# ==========================================

@app.route('/')
def tela_home():
    # Agora a primeira página do sistema será a home.html
    return render_template('home.html')

# ==========================================
# 1. TELA E LÓGICA DE LOGIN
# ==========================================
@app.route('/')
def tela_login():
    return render_template('login.html')

@app.route('/autenticar', methods=['POST'])
def autenticar():
    email = request.form['email']
    senha = request.form['senha']
    
    try:
        conectar = obter_conexao()
        cursor = conectar.cursor(dictionary=True)
        
        # Buscamos apenas pelo e-mail para validar a senha criptografada depois
        query = "SELECT id_cliente, nome_completo, senha FROM cadastro WHERE email = %s"
        cursor.execute(query, (email,))
        usuario = cursor.fetchone()
        
        cursor.close()
        conectar.close()
        
        # Valida se o usuário existe e se a senha confere com o hash do banco
        if usuario and check_password_hash(usuario['senha'], senha):
            # Salva os dados na sessão segura do servidor
            session['id_cliente'] = usuario['id_cliente']
            session['nome_completo'] = usuario['nome_completo']
            return redirect(url_for('tela_solicitacao'))
        else:
            return "E-mail ou senha incorretos! Volte e tente novamente."
            
    except mysql.connector.Error as erro:
        return f"Erro ao autenticar: {erro}"

# ==========================================
# 2. TELA E LÓGICA DE CADASTRO DE USUÁRIO
# ==========================================
@app.route('/cadastro')
def tela_cadastro():
    return render_template('cadastro.html')

@app.route('/cadastrar_usuario', methods=['POST'])
def cadastrar_usuario():
    nome = request.form['nome']
    celular = request.form['celular']
    cpf = request.form['CPF']
    email = request.form['email']
    senha = request.form['senha']
    data_nascimento = request.form['data_nascimento']
    cidade = request.form['cidade']
    
    # Criptografa a senha antes de salvar no banco de dados
    senha_criptografada = generate_password_hash(senha)
    
    try:
        conectar = obter_conexao()
        cursor = conectar.cursor()
        
        query = """
            INSERT INTO cadastro (nome, celular, CPF, email, senha, data_nascimento, cidade, estado) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        valores = (nome, celular, cpf, email, senha_criptografada, data_nascimento, cidade)
        cursor.execute(query, valores)
        
        conectar.commit()
        cursor.close()
        conectar.close()
        
        return redirect(url_for('tela_login'))
        
    except mysql.connector.Error as erro:
        return f"Erro ao cadastrar usuário: {erro}"

# ==========================================
# 3. TELA E LÓGICA DE SOLICITAÇÃO (CHAMADOS)
# ==========================================
@app.route('/solicitacao')
def tela_solicitacao():
    # Impede o acesso de usuários que não estão logados na sessão
    if 'id_cliente' not in session:
        return redirect(url_for('tela_login'))
        
    # Agora pegamos o id diretamente da sessão, sem expor na URL
    return render_template('solicitacao.html', id_cliente=session['id_cliente'], nome=session['nome_completo'])

@app.route('/criar_chamado', methods=['POST'])
def criar_chamado():
    if 'id_cliente' not in session:
        return redirect(url_for('tela_login'))

    id_cliente = session['id_cliente']
    descricao = request.form['descricao']
    
    data_abertura = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    status = 'Aberto'
    id_tecnico = None 
    data_fechamento = None
    valor = 0.0
    
    try:
        conectar = obter_conexao()
        cursor = conectar.cursor()
        
        query_chamado = """
            INSERT INTO chamados (id_cliente, id_tecnico, descricao, data_abertura, data_fechamento, status, valor) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        valores_chamado = (id_cliente, id_tecnico, descricao, data_abertura, data_fechamento, status, valor)
        cursor.execute(query_chamado, valores_chamado)
        
        id_chamado_gerado = cursor.lastrowid
        
        query_historico = """
            INSERT INTO historico (id_chamado, data_evento, descricao) 
            VALUES (%s, %s, %s)
        """
        valores_historico = (id_chamado_gerado, data_abertura, "Chamado aberto pelo cliente.")
        cursor.execute(query_historico, valores_historico)
        
        conectar.commit()
        cursor.close()
        conectar.close()
        
        return f"Chamado nº {id_chamado_gerado} aberto com sucesso!"
        
    except mysql.connector.Error as erro:
        return f"Erro ao criar chamado: {erro}"

# Rota para deslogar do sistema de forma limpa
@app.route('/sair')
def sair():
    session.clear()
    return redirect(url_for('tela_login'))


if __name__ == '__main__':
    app.run(debug=True)
