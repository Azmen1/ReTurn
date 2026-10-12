from systems.combat import calcular_cura


def slot_equipamento(item):
    if item.tipo in ("arma", "armadura"):
        return item.tipo
    return None


def equipar_item(player, item):
    slot = slot_equipamento(item)
    if slot is None:
        return False, "ITEM NAO EQUIPAVEL"
    anterior = player.equipamentos[slot]
    player.equipamentos[slot] = item
    if anterior is not None:
        player.inventory.append(anterior)
    return True, f"PLAYER equipou {item.nome}"


def desequipar_item(player, slot):
    if slot not in ("arma", "armadura", "totem"):
        return False, "SLOT INVALIDO"
    item = player.equipamentos.get(slot)
    if item is None:
        return False, "SLOT VAZIO"
    player.equipamentos[slot] = None
    player.inventory.append(item)
    return True, f"PLAYER desequipou {item.nome}"


def aplicar_consumivel(player, item):
    if item.tipo == "cura" or (item.tipo == "totem" and item.habilidade == "cura"):
        cura = calcular_cura(item, player)
        if cura <= 0:
            return False, "SEM HP PARA RECUPERAR", {"tipo": "cura", "valor": 0}
        player.hp += cura
        return True, f"PLAYER usou {item.nome} (+{cura} HP)", {"tipo": "cura", "valor": cura}

    if item.tipo == "buff_atk" or (item.tipo == "totem" and item.habilidade == "buff_atk"):
        player.atk += int(item.valor)
        return True, f"PLAYER usou {item.nome} (+{item.valor} ATK)", {"tipo": "buff_atk", "valor": int(item.valor)}

    if item.tipo == "buff_defesa" or (item.tipo == "totem" and item.habilidade == "buff_defesa"):
        player.def_ += int(item.valor)
        return True, f"PLAYER usou {item.nome} (+{item.valor} DEF)", {"tipo": "buff_defesa", "valor": int(item.valor)}

    return False, "ITEM NAO UTILIZAVEL", {"tipo": item.tipo, "valor": 0}


def usar_item_do_inventario(player, item):
    if item not in player.inventory:
        return False, "ITEM NAO ESTA NO INVENTARIO", None
    if slot_equipamento(item) is not None:
        ok, mensagem = equipar_item(player, item)
        if ok:
            player.inventory.remove(item)
        return ok, mensagem, {"tipo": "equipamento", "valor": 0}
    ok, mensagem, efeito = aplicar_consumivel(player, item)
    if ok:
        player.inventory.remove(item)
    return ok, mensagem, efeito
