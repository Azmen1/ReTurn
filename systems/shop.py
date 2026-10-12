from data.items import ITEMS
from data.shop import SHOP_CATALOG, SHOP_WAVES, itens_disponiveis, preco_venda
from entities.item import Item
from systems.items import usar_item_do_inventario, desequipar_item


class ShopSession:
    def __init__(self, onda_chefe, purchased_limits=None):
        self.onda_chefe = int(onda_chefe)
        self.valid = self.onda_chefe in SHOP_WAVES
        self.stock = {
            item_id: SHOP_CATALOG[item_id]["estoque"]
            for item_id in itens_disponiveis(self.onda_chefe)
        }
        self.purchased_limits = purchased_limits if purchased_limits is not None else set()
        self.closed = not self.valid

    def available(self, item_id):
        return item_id in self.stock

    def close(self):
        if self.closed:
            return False
        self.closed = True
        return True


def comprar(player, session, item_id):
    if session.closed or not session.valid:
        return False, "LOJA FECHADA"
    oferta = SHOP_CATALOG.get(item_id)
    if oferta is None or not session.available(item_id):
        return False, "OFERTA INDISPONIVEL"
    if session.stock[item_id] <= 0:
        return False, "ESTOQUE ESGOTADO"
    if oferta.get("limite_partida") and item_id in session.purchased_limits:
        return False, "LIMITE DE COMPRA ATINGIDO"
    preco = oferta["preco_compra"]
    if player.gold < preco:
        return False, "OURO INSUFICIENTE"
    item = Item(**ITEMS[item_id])
    player.gold -= preco
    player.gold_spent += preco
    player.inventory.append(item)
    session.stock[item_id] -= 1
    if oferta.get("limite_partida"):
        session.purchased_limits.add(item_id)
    return True, f"COMPRADO {item.nome}"


def vender(player, session, item):
    if session.closed:
        return False, "LOJA FECHADA"
    if item not in player.inventory:
        return False, "ITEM NAO ESTA NO INVENTARIO"
    item_id = getattr(item, "item_id", None)
    if item_id not in SHOP_CATALOG:
        return False, "ITEM SEM PRECO"
    preco = preco_venda(item_id)
    player.inventory.remove(item)
    player.gold += preco
    player.gold_from_sales += preco
    return True, f"VENDIDO {item.nome} (+{preco} OURO)"


def preparar(player, item=None, slot=None, session=None):
    if session is not None and session.closed:
        return False, "LOJA FECHADA", None
    if item is not None:
        return usar_item_do_inventario(player, item)
    if slot is not None:
        ok, mensagem = desequipar_item(player, slot)
        return ok, mensagem, None
    return False, "SELECAO INVALIDA", None
