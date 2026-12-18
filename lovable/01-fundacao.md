# Fase 1 — Fundação: login, clientes, contas e permissões

> Cole o texto abaixo da linha no chat do Lovable, com o Supabase já conectado ao projeto.

---

Crie a base da plataforma **NBN Prestação de Contas**, seguindo o Knowledge do projeto. Nesta fase: login, cadastro de clientes e contas, permissões e o esqueleto de navegação. Ainda **não** faça importação de extrato.

## Banco de dados (Supabase, com RLS em todas as tabelas)

```sql
create type papel_org as enum ('admin_nbn','analista_nbn');
create type papel_cliente as enum ('gestor_cliente','leitura_cliente');
create type tipo_conta as enum ('principal','salario','taxa_extra','capital','poupanca','outra');

create table organizacoes (
  id uuid primary key default gen_random_uuid(),
  nome text not null, cnpj text, created_at timestamptz default now()
);
create table membros_org (
  org_id uuid references organizacoes on delete cascade,
  user_id uuid references auth.users on delete cascade,
  papel papel_org not null, primary key (org_id, user_id)
);
create table clientes (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references organizacoes on delete cascade,
  nome text not null,             -- "Condomínio Residencial ..."
  nome_curto text,                -- usado em rodapés e nomes de arquivo
  cnpj text not null, cidade text, uf text,
  logo_path text,                 -- arquivo no Storage
  ativo boolean default true, created_at timestamptz default now()
);
create table acessos_cliente (
  cliente_id uuid references clientes on delete cascade,
  user_id uuid references auth.users on delete cascade,
  papel papel_cliente not null, primary key (cliente_id, user_id)
);
create table contas (
  id uuid primary key default gen_random_uuid(),
  cliente_id uuid not null references clientes on delete cascade,
  banco text not null default 'SICOOB',
  cooperativa_agencia text,        -- ex.: "3360-0"
  numero text not null,            -- ex.: "55.249-6"
  tipo tipo_conta not null,
  descricao text,                  -- ex.: "Recebe a taxa extra de 12 parcelas"
  base_conferencia boolean default false,  -- a conta principal
  ativa boolean default true
);
create table perfis (
  user_id uuid primary key references auth.users on delete cascade,
  nome text not null, telefone text
);
```

### Funções de acesso (security definer) para as políticas RLS
- `is_org_member(org)`: o usuário está em `membros_org`.
- `can_see_cliente(cli)`: membro da organização do cliente **ou** com linha em `acessos_cliente`.
- `can_edit_cliente(cli)`: `admin_nbn`/`analista_nbn` da organização **ou** `gestor_cliente` do cliente.
- `is_admin(org)`.

### Políticas
- `clientes`, `contas` e `acessos_cliente`: leitura para `can_see_cliente`; escrita só para `admin_nbn` e `analista_nbn`.
- `membros_org`: leitura para membros; escrita só para `admin_nbn`.
- `perfis`: cada um lê e edita o seu; membros da organização leem os perfis dos usuários dos seus clientes.

### Storage
- Bucket privado `documentos`, com caminho `{cliente_id}/...`.
- Políticas de leitura e escrita pela mesma regra `can_see_cliente` / `can_edit_cliente`, tirando o `cliente_id` do primeiro segmento do caminho.

## Telas
1. **Login.** Entrar, criar conta e esqueci a senha. Sem convite, o usuário vê "Aguardando liberação de acesso".
2. **Seletor de cliente**, no topo e sempre visível:
   - lista os clientes que o usuário vê, com busca;
   - guarda o último cliente escolhido em `localStorage`.
3. **Clientes** (só para NBN):
   - lista com status;
   - formulário com nome, nome curto, CNPJ (com máscara e validação de dígitos), cidade/UF e logo (upload para o Storage, com prévia).
4. **Contas do cliente:**
   - tabela com banco, cooperativa/agência, número, tipo e descrição;
   - marcar a conta "base da conferência" (só uma por cliente).
5. **Acessos do cliente:**
   - convidar por e-mail com o papel `gestor_cliente` ou `leitura_cliente`;
   - listar quem tem acesso e remover.
6. **Equipe NBN** (só `admin_nbn`): membros da organização e seus papéis.
7. **Painel do cliente** (página inicial depois de escolher o cliente):
   - cabeçalho com logo, nome, CNPJ e as contas;
   - por enquanto, um cartão por mês do ano escolhido (seletor de ano), com o texto "Sem dados importados".

## Navegação
- Menu lateral: Painel · Competências (desativado nesta fase) · Gestões (desativado) · Documentos do período (desativado) · Cadastro do cliente · Equipe NBN.
- No celular, o menu vira gaveta.

## Dados iniciais
Crie a organização "NBN Gestão e Negócios" e torne `admin_nbn` o primeiro usuário que se cadastrar, por uma função de bootstrap. Não crie clientes de exemplo.

## Pronto quando
- Um admin cadastra um cliente com 4 contas, convida um síndico como `gestor_cliente` e, logado como síndico, vê só esse cliente.
- Um usuário de outro cliente não vê nada desse cliente, nem pela API (teste as políticas RLS).
