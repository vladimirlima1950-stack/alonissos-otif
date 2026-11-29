<?php
session_start();
require 'conexao.php'; // usa o mesmo $pdo do login.php

if (!isset($_SESSION['logado']) || $_SESSION['logado'] !== true) {
    header("Location: login.php");
    exit;
}

$cliente = $_SESSION['usuario'];
$emailCliente = $_SESSION['email'];
$nomeClienteTela = $_SESSION['nome'] ?? $cliente;

$railway_base = "https://cozy-vision-production-6526.up.railway.app";



$idioma = strtoupper($_SESSION['idioma'] ?? 'PT');

if ($idioma === 'EN') {

    $txt = [

        'titulo' => 'Customer Service Level - OTIF File Upload',

        'cliente' => 'Client',

        'pedidos' => 'Orders File (.csv or .xlsx)',

        'faturamentos' => 'Billing File (.csv or .xlsx)',

        'botao' => 'Upload files and start processing',

        'sucesso1' => 'Files uploaded successfully!',

        'sucesso2' => 'Processing has started automatically.',

        'sucesso3' => 'The results will be sent to the registered email address.',

        'voltar' => 'Return to MUPE Consultoria Website',

        'instrucao_pedidos' =>
            'The file must contain: 1) order identification in the first column; 2) customer identification in the second column; 3) customer requested date in DD/MM/YYYY format in the third column; 4) SKU/article/product/item identification in the fourth column; and 5) quantity ordered by the customer in the fifth column. All columns must be formatted as text except the date column.',

        'instrucao_faturamentos' =>
            'The file must contain: 1) billing date in DD/MM/YYYY format in the first column; 2) customer identification in the second column; 3) SKU/article/product/item identification in the third column; 4) billed quantity in the fourth column; and 5) order identification in the fifth column. All columns must be formatted as text except the date column.'

    ];

} else {

    $txt = [

        'titulo' => 'Envio de Arquivos Nível de Serviço ao Cliente - OTIF',

        'cliente' => 'Cliente identificado',

        'pedidos' => 'Arquivo de Pedidos (.csv ou .xlsx)',

        'faturamentos' => 'Arquivo de Faturamentos (.csv ou .xlsx)',

        'botao' => 'Enviar arquivos e iniciar processamento',

        'sucesso1' => 'Arquivos enviados com sucesso!',

        'sucesso2' => 'O processamento foi iniciado automaticamente.',

        'sucesso3' => 'O resultado será enviado para o e‑mail cadastrado.',

        'voltar' => 'Voltar ao site MUPE Consultoria',

        'instrucao_pedidos' =>
            'O arquivo deve conter: 1) identificação do pedido na primeira coluna; 2) identificação do cliente na segunda coluna; 3) data desejada pelo cliente no formato DD/MM/AAAA na terceira coluna; 4) identificação do sku/artigo/produto/item na quarta coluna; 5) quantidade pedida pelo cliente na quinta coluna. Todas as colunas devem ser formatadas como texto, exceto a coluna contendo datas.',

        'instrucao_faturamentos' =>
            'O arquivo deve conter: 1) data do faturamento no formato DD/MM/AAAA na primeira coluna; 2) identificação do cliente na segunda coluna; 3) identificação do sku/artigo/produto/item na terceira coluna; 4) quantidade faturada na quarta coluna; 5) identificação do pedido na quinta coluna. Todas as colunas devem ser formatadas como texto, exceto a coluna contendo datas.'

    ];
}




/* ============================================================
   FUNÇÃO ORIGINAL — NÃO ALTERADA
============================================================ */
function enviarArquivoOTIF($campo, $endpoint, $railway_base) {
    if (!isset($_FILES[$campo]) || $_FILES[$campo]['error'] !== UPLOAD_ERR_OK) {
        return ['status' => 'erro', 'mensagem' => "Arquivo '$campo' não enviado."];
    }

    $arquivo = $_FILES[$campo];
    $ext = strtolower(pathinfo($arquivo['name'], PATHINFO_EXTENSION));

    if (!in_array($ext, ['csv', 'xls', 'xlsx'])) {
		return [
			'status' => 'erro',
			'mensagem' => "Erro: o arquivo '$campo' deve ser .csv, .xls ou .xlsx"
		];
	}

    $mime = mime_content_type($arquivo['tmp_name']);

    $curl = curl_init();
    curl_setopt_array($curl, [
        CURLOPT_URL => "$railway_base/$endpoint",
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => [
            "file" => curl_file_create($arquivo['tmp_name'], $mime, basename($arquivo['name']))
        ],
        CURLOPT_RETURNTRANSFER => true
    ]);

    $resposta = curl_exec($curl);
    curl_close($curl);

    return json_decode($resposta, true);
}

$mensagens = [];
$processado = false;

/* ============================================================
   PROCESSAMENTO ORIGINAL — NÃO ALTERADO
============================================================ */
if ($_SERVER['REQUEST_METHOD'] === 'POST') {

    $respPedidos = enviarArquivoOTIF("pedidos", "upload_pedidos", $railway_base);
    $respFaturamentos = enviarArquivoOTIF("faturamentos", "upload_faturamentos", $railway_base);

    $pedidosOK = ($respPedidos['status'] === 'ok');
    $faturamentosOK = ($respFaturamentos['status'] === 'ok');

    $mensagens[] = "Pedidos: " . ($respPedidos['mensagem'] ?? '');
    $mensagens[] = "Faturamentos: " . ($respFaturamentos['mensagem'] ?? '');

    /* ============================================================
       SOMENTE REGISTRA SE AMBOS ESTIVEREM OK (como você confirmou)
    ============================================================ */
    if ($pedidosOK && $faturamentosOK) {

        // REGISTRA O UPLOAD DO MÓDULO OTIF
        $stmt = $pdo->prepare("INSERT INTO uploads (cliente_id, tipo_arquivo) VALUES (:cliente_id, 'otif')");
        $stmt->execute([':cliente_id' => $cliente]);

        // PROCESSAMENTO ORIGINAL — NÃO ALTERADO
        $curl = curl_init();
        curl_setopt_array($curl, [
            CURLOPT_URL => "$railway_base/processar_otif?email="
			. urlencode($emailCliente)
			. "&nome="
			. urlencode($nomeClienteTela)
			. "&idioma="
			. urlencode($idioma),
            CURLOPT_RETURNTRANSFER => false,
            CURLOPT_TIMEOUT => 2
        ]);

        curl_exec($curl);
        curl_close($curl);

        $mensagens[] = "Processamento iniciado. Você receberá o resultado por e‑mail.";
        $processado = true;
    }
}
?>

<!DOCTYPE html>
<html lang="<?= $idioma === 'EN' ? 'en' : 'pt-br' ?>">
<head>
<meta charset="UTF-8">
<title><?= $txt['titulo'] ?> - MUPE Consultoria</title>

<style>
body {
    font-family: Arial, sans-serif;
    background: #f3f4f6;
    margin: 0;
    padding: 0;
}

.container {
    max-width: 700px;
    margin: 40px auto;
    background: #ffffff;
    padding: 30px;
    border-radius: 10px;
    box-shadow: 0 8px 20px rgba(0,0,0,0.08);
}

h2 {
    margin-top: 0;
    font-size: 24px;
    color: #1f2933;
    border-bottom: 1px solid #e5e7eb;
    padding-bottom: 8px;
}

h3 {
    margin-top: 25px;
    color: #374151;
}

label {
    font-weight: bold;
    margin-top: 15px;
    display: block;
}

input[type="file"] {
    margin-top: 5px;
}

button {
    width: 100%;
    padding: 12px;
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    font-size: 15px;
    cursor: pointer;
    margin-top: 20px;
}

button:hover {
    background: #1d4ed8;
}

.msg {
    background: #e0f2fe;
    padding: 10px;
    border-radius: 6px;
    margin-top: 15px;
    color: #0369a1;
    font-size: 14px;
}

.sucesso {
    background: #dcfce7;
    padding: 15px;
    border-radius: 6px;
    margin-top: 20px;
    color: #166534;
    font-size: 15px;
    border-left: 5px solid #16a34a;
}

.botao-voltar {
    display: inline-block;
    margin-top: 20px;
    padding: 12px 20px;
    background: #2563eb;
    color: white;
    border-radius: 6px;
    text-decoration: none;
    font-size: 15px;
}

.botao-voltar:hover {
    background: #1d4ed8;
}
</style>

</head>

<body>

<div class="container">

<h2><?= $txt['titulo'] ?></h2>

<p><?= $txt['cliente'] ?>: <strong><?= htmlspecialchars($_SESSION['nome']) ?></strong></p>

<form method="POST" enctype="multipart/form-data">

<h3><?= $txt['pedidos'] ?></h3>

<p style="font-size:14px; color:#374151; background:#f9fafb; padding:10px; border-left:4px solid #2563eb; border-radius:6px;">
    <?= $txt['instrucao_pedidos'] ?>
</p>

<input type="file" name="pedidos" required>


<h3><?= $txt['faturamentos'] ?></h3>

<p style="font-size:14px; color:#374151; background:#f9fafb; padding:10px; border-left:4px solid #2563eb; border-radius:6px;">
    <?= $txt['instrucao_faturamentos'] ?>
</p>


<input type="file" name="faturamentos" required>

<button type="submit"><?= $txt['botao'] ?></button>

</form>

<?php if (!empty($mensagens)): ?>
<div class="msg">
    <?php foreach ($mensagens as $m): ?>
        <p><?= htmlspecialchars($m) ?></p>
    <?php endforeach; ?>
</div>
<?php endif; ?>

<?php if ($processado): ?>
<div class="sucesso">
    <strong><?= $txt['sucesso1'] ?></strong>
    <p><?= $txt['sucesso2'] ?></p>
    <p><?= $txt['sucesso3'] ?></p>
</div>

<a href="https://mupeconsult.com/" class="botao-voltar">
    <?= $txt['voltar'] ?>
</a>
<?php endif; ?>

</div>

</body>
</html>
