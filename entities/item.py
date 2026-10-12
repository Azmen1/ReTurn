class Item:
	def __init__(self, nome, tipo, valor=0, *, item_id=None, bonus_atk=0, bonus_defesa=0, habilidade=None, percentual_cura=None):
		self.item_id = item_id
		self.nome = nome
		self.tipo = tipo
		self.valor = valor
		self.bonus_atk = int(bonus_atk)
		self.bonus_defesa = int(bonus_defesa)
		self.habilidade = habilidade
		self.percentual_cura = percentual_cura
		self.efeito = {
			"item_id": item_id,
			"tipo": tipo,
			"valor": valor,
			"habilidade": habilidade,
			"percentual_cura": percentual_cura,
		}

	def __repr__(self):
		return f"Item(nome={self.nome!r}, tipo={self.tipo!r}, valor={self.valor!r})"
	