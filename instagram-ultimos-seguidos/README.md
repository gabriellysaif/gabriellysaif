# Últimas pessoas seguidas no Instagram

Script em Python (sem dependências) que mostra as contas que um perfil começou a seguir por último.

## Por que não é "só digitar o @"?
O Instagram **não informa publicamente a data** em que alguém seguiu outra conta, e não existe API oficial para isso. Ferramentas que prometem isso fazendo login automático e raspando dados violam os Termos de Uso e podem levar ao bloqueio da conta. Por isso o programa usa duas fontes confiáveis:

### 1. Exportação de dados (datas exatas, para a sua conta)
1. No app: **Configurações → Central de Contas → Suas informações e permissões → Baixar suas informações**.
2. Escolha **Seguidores e seguindo**, formato **JSON**.
3. Descompacte e rode:

```bash
python3 ultimos_seguidos.py export connections/followers_and_following/following.json -n 20
python3 ultimos_seguidos.py export following.json --desde 2026-11-01   # só a partir de uma data
python3 ultimos_seguidos.py export following.json -n 0 --json          # todas, em JSON
```

### 2. Comparação de listas (para qualquer perfil que você consiga ver)
Salve a lista "Seguindo" em dois momentos diferentes (um @ por linha em `.txt`, ou `.csv`/`.json`) e compare:

```bash
python3 ultimos_seguidos.py diff antes.txt depois.txt
```

Mostra quem **passou a seguir** e quem **deixou de seguir** entre as duas datas.

> Dica: na aba "Seguindo" de um perfil, a ordem padrão costuma listar primeiro as contas seguidas mais recentemente — mas é só uma aproximação, sem datas.

Exemplos prontos para testar estão na pasta `exemplos/`.
