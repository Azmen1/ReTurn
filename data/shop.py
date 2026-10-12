GOLD_REWARDS = {
    "COMUM": {1: 10, 2: 15, 3: 20, 4: 25},
    "ELITE": {1: 20, 2: 30, 3: 40, 4: 50},
    "CHEFE": {1: 30, 2: 45, 3: 60, 4: 75},
}

SHOP_WAVES = (5, 10, 15, 20)

SHOP_CATALOG = {
    "pocao": {"preco_compra": 15, "primeira_loja": 5, "estoque": 2},
    "pocao_grande": {"preco_compra": 30, "primeira_loja": 5, "estoque": 1},
    "espada_curta": {"preco_compra": 30, "primeira_loja": 5, "estoque": 1},
    "colete": {"preco_compra": 30, "primeira_loja": 5, "estoque": 1},
    "machado": {"preco_compra": 45, "primeira_loja": 10, "estoque": 1},
    "armadura_ferro": {"preco_compra": 60, "primeira_loja": 10, "estoque": 1},
    "totem_vitalidade": {"preco_compra": 35, "primeira_loja": 10, "estoque": 1},
    "tonico_forca": {"preco_compra": 90, "primeira_loja": 10, "estoque": 1, "limite_partida": 1},
    "elixir_defesa": {"preco_compra": 75, "primeira_loja": 10, "estoque": 1, "limite_partida": 1},
    "totem_furia": {"preco_compra": 160, "primeira_loja": 15, "estoque": 1, "limite_partida": 1},
}


def preco_venda(item_id):
    oferta = SHOP_CATALOG.get(item_id)
    if oferta is None:
        return None
    return oferta["preco_compra"] * 40 // 100


def recompensa_ouro(tier, category):
    return GOLD_REWARDS.get(category, {}).get(int(tier), 0)


def itens_disponiveis(onda_chefe):
    return [item_id for item_id, oferta in SHOP_CATALOG.items() if oferta["primeira_loja"] <= onda_chefe]
