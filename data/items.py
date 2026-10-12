WEAPON_ITEMS = {
	"espada_curta": {
		"item_id": "espada_curta",
		"nome": "Espada Curta",
		"tipo": "arma",
		"valor": 0,
		"bonus_atk": 2,
	},
	"machado": {
		"item_id": "machado",
		"nome": "Machado",
		"tipo": "arma",
		"valor": 0,
		"bonus_atk": 3,
	},
}

ARMOR_ITEMS = {
	"colete": {
		"item_id": "colete",
		"nome": "Colete",
		"tipo": "armadura",
		"valor": 0,
		"bonus_defesa": 2,
	},
	"armadura_ferro": {
		"item_id": "armadura_ferro",
		"nome": "Armadura de Ferro",
		"tipo": "armadura",
		"valor": 0,
		"bonus_defesa": 4,
	},
}

CONSUMABLE_ITEMS = {
	"pocao": {
		"item_id": "pocao",
		"nome": "Pocao de Cura",
		"tipo": "cura",
		"valor": 10,
	},
	"pocao_grande": {
		"item_id": "pocao_grande",
		"nome": "Pocao Grande",
		"tipo": "cura",
		"valor": 20,
	},
	"tonico_forca": {
		"item_id": "tonico_forca",
		"nome": "Tonico de Forca",
		"tipo": "buff_atk",
		"valor": 3,
	},
	"elixir_defesa": {
		"item_id": "elixir_defesa",
		"nome": "Elixir de Defesa",
		"tipo": "buff_defesa",
		"valor": 3,
	},
}

TOTEM_ITEMS = {
	"totem_vitalidade": {
		"item_id": "totem_vitalidade",
		"nome": "Totem da Vitalidade",
		"tipo": "totem",
		"valor": 15,
		"habilidade": "cura",
	},
	"totem_furia": {
		"item_id": "totem_furia",
		"nome": "Totem da Furia",
		"tipo": "totem",
		"valor": 5,
		"habilidade": "buff_atk",
	},
}

ITEMS = {
	**WEAPON_ITEMS,
	**ARMOR_ITEMS,
	**CONSUMABLE_ITEMS,
	**TOTEM_ITEMS,
}
