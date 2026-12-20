local CurioTypes = {
	body="Body",
	ccrave="CCrave",
	drink="Drink",
	food="Food",
	fountain="Fountain",
	haunted="Haunted",
	knowledge="Knowledge",
	reflective="Reflective",
	torture="Torture",
	scrounging="Scrounging",
	treasure="Treasure",
	unholy="Unholy",
	worship="Worship",
}

local Dungeons = {
	ruins = {name="Ruins"},
	weald = {name="Weald"},
	cove = {name="Cove"},
	warrens = {name="Warrens"},
	courtyard = {name="Courtyard"},
	farmstead = {name="Farmstead"},
}

local Locations = {
	corridor = {
		name = "Corridor",
		icon = "Marker curio",
		link = "Dungeon Map#Corridors",
	},
	curio_room = {
		name = "Curio Room",
		icon = "Room curio",
		link = "Dungeon Map#Rooms",
	},
	treasure_room = {
		name = "Treasure Room",
		icon = "Room treasure",
		link = "Dungeon Map#Rooms",
	},
	secret_room = {
		name = "Secret Room",
		icon = "Marker secret",
		link = "Secret Room",
	},
}

local Items = {
	hand = "Byhand",

	-- regular provisions
	antivenom = "Antivenom",
	bandage = "Bandage",
	dog_treats = "Dog Treats",
	holy_water = "Holy Water",
	medicinal_herbs = "Medicinal Herbs",
	shovel = "Shovel",
	skeleton_key = "Skeleton Key",
	torch = "Torch",

	blood = "The Blood",

	-- quest items
	consecrated_essence = "Consecrated Essence",
	potent_salve = "Potent Salve",
	pineal_gland = "Pineal Gland",
	pick_axe = "Pick-Axe",
}

local GoodResults = {
	loot = {
		icon = "Loot.curio tracker",
	},
	heirloom = {
		icon = "Currency.portrait.icon",
	},
	buff = {
		icon = "Buff.curio tracker",
		prefix = "Buff (until camp):",
	},
	heal = {
		icon = "Heal gen.curio tracker",
		prefix = "Heal"
	},
	reduce_stress = {
		icon = "Heal stress.curio tracker",
		prefix = "Reduce [[Stress (Darkest Dungeon)|Stress]]:",
	},
	scouting = {
		icon = "Scout Ahead",
		prefix = "[[Scouting]]"
	},
	positive_quirk = {
		icon = "Quirk pos.curio tracker",
		prefix = "[[Quirks (Darkest Dungeon)|Positive Quirk]]:"
	},
	positive_quirk_random = {
		icon = "Quirk pos.curio tracker",
		prefix = "Random [[Quirks (Darkest Dungeon)|Positive Quirk]]"
	},
	torch = {
		icon = "Torch",
	},
	journal = {
		icon = "Inv journal page",
		prefix = "[[Journal]] Entry"
	},
	remove_negative_quirk = {
		icon = "Purge neg.curio tracker",
		prefix = "Remove Random [[Quirks (Darkest Dungeon)|Negative Quirk]]"
	},
	torchlight = {
		icon = "Torch up.curio tracker",
	},
	blood = {
		icon = "The Blood",
	},
	firewood = {
		icon = "Firewood",
	},

	-- quests
	quest_activate = {
		icon = "Quest activate 1",
		prefix = "Quest Progress",
	},
	holy_relic = {
		icon = "Holy Relic",
		prefix = "Holy Relic",
	},
	medicine = {
		icon = "Medicine",
		prefix = "Medicine",
	},
	ancestors_relic = {
		icon = "Inv quest item-ancestors crate",
		prefix = "Ancestor's Relic",
	},
	grain_sack = {
		icon = "Grain Sack",
		prefix = "Grain Sack",
	},

	shards = {
		icon = "Shard",
	},
}

local BadResults = {
	stress = {
		icon = "Stress.curio tracker",
		prefix = "[[Stress (Darkest Dungeon)|Stress]]"
	},
	bleed = {
		icon = "Poptext bleed",
		prefix = "[[Bleed (Darkest Dungeon)|Bleed]]"
	},
	blight = {
		icon = "Poptext poison",
		prefix = "[[Blight (Darkest Dungeon)|Blight]]"
	},
	debuff = {
		icon = "Debuff.curio tracker",
		prefix = "Debuff (until camp):"
	},
	disease = {
		icon = "Poptext disease",
		prefix = "[[Disease (Darkest Dungeon)|Disease]]:"
	},
	disease_random = {
		icon = "Poptext disease",
		prefix = "Random [[Disease (Darkest Dungeon)|Disease]]"
	},
	negative_quirk = {
		icon = "Quirk neg.curio tracker",
		prefix = "[[Quirks (Darkest Dungeon)|Negative Quirk]]:"
	},
	negative_quirk_random = {
		icon = "Quirk neg.curio tracker",
		prefix = "Random [[Quirks (Darkest Dungeon)|Negative Quirk]]"
	},
	decrease_light = {
		icon = "Abandon Hope",
	},
	summon = {
		icon = "Summon.curio tracker",
		prefix = "Summon",
	},
	crimson_curse = {
		icon = "Poptext vampire resist",
		prefix = "[[Crimson Curse (Darkest Dungeon)|Crimson Curse]]"
	}
}

local NeutralResults = {
	nothing = {
		icon = "Nothing.curio tracker",
		prefix = "Nothing"
	},
}

-- denormalise table
local ResultTypes = {}

for id, result in pairs(GoodResults) do
	result.status = "good"
	ResultTypes[id] = result
end

for id, result in pairs(BadResults) do
	result.status = "bad"
	ResultTypes[id] = result
end

for id, result in pairs(NeutralResults) do
	result.status = "neutral"
	ResultTypes[id] = result
end


local function Result(
	chance, -- float
	result_type, -- ResultType.id
	effect, -- optional[str]
	description -- optional[str]
)
	if ResultTypes[result_type] == nil then
		error("Invalid result_type: " .. result_type)
	end
	return {
		chance=chance,
		result_type=result_type,
		effect=effect,
		description=description,
	}
end


local function Interaction(
	item, -- Item.id
	results -- list[Result]
)
	if Items[item] == nil then
		error("Invalid item: " .. item)
	end
	return {
		item=item,
		results=results,
	}
end


local function Curio(
	name, -- str
	types, -- list[Type.id]
	description, -- optional[str]
	interactions, -- list[Interaction]
	notes -- optional[str]
)
	for _, t in ipairs(types) do
		if CurioTypes[t] == nil then
			error("Invalid curio type: " .. t)
		end
	end
	return {
		name=name,
		types=types,
		description=description,
		dungeon=dungeon,
		location=location,
		interactions=interactions,
		notes=notes,
	}
end


-- START CURIO DEFINITIONS
local AllCorridor = { id = "corridor",

Curio("Crate", {"treasure"}, nil, {
	Interaction("hand", {
		Result(0.75, "heirloom", "[[Heirloom]]", "The crate contains stashed heirlooms!"),
		Result(0.25, "nothing", nil, "The crate is empty"),
	})
}),

Curio("Discarded Pack", {"scrounging", "ccrave", "treasure"}, nil, {
	Interaction("hand", {
		Result(0.6, "loot", "Supplies x1 + Gold/Gems x2 + Journal Entry", "The pack contains loot!"),
		Result(0.2, "scouting", nil, "The pack has a map inside it!"),
		Result(0.2, "nothing", nil, "The pack has already been looted."),
	})
}),

Curio("Sack", {"scrounging"}, nil, {
	Interaction("hand", {
		Result(0.75, "loot", "Gold", "The sack's contents are yours..."),
		Result(0.25, "nothing", nil, "The sack is empty."),
	})
}),

Curio("Sconce", {"scrounging"}, nil, {
	Interaction("hand", {
		Result(1, "torch", "[[Torch]]", "You salvage the unburned torch."),
	})
}),

Curio("Shambler's Altar", {}, 'It says: "The sacrifice of fire is the gate to ruin! Place a torch if you crave the void!"', {
	Interaction("torch", {
		Result(1, "summon", "[[Shambler (Darkest Dungeon)|Shambler]]", "A terrifying figure emerges from the darkness!"),
	}),
	Interaction("hand", {
		Result(1, "nothing", nil, "Touching the altar has no effect."),
	})
}),

Curio("Stack of Books", {"knowledge"}, "A stack of literary treasures in an unlikely location.", {
	Interaction("torch", {
		Result(1, "stress", "+100", "The hero destroyed knowledge, and now must bear the guilt of it!"),
	}),
	Interaction("hand", {
		Result(0.222, "positive_quirk_random", nil, "Reading a few pages has a lasting effect on the hero..."),
		Result(0.167, "journal", nil, ""),
		Result(0.222, "stress", "+25", "The hero reads a most unsettling passage."),
		Result(0.111, "negative_quirk_random", nil, "Reading a few pages has a lasting effect on the hero..."),
		Result(0.111, "decrease_light", "Decrease [[Light Meter]] by 25", "The hero reads a most unsettling passage."),
		Result(0.167, "nothing", nil, "The volumes are desiccated and unremarkable."),
	})
}),

Curio("Throbbing Cocoons (Infestation)", {}, "Shifting and bulging organisms hide behind translucent walls.", {
	Interaction("hand", {
		Result(1, "summon", "[[Gatekeeper]] and mixture of [[Manservant]]s, [[Supplicant (Darkest Dungeon)|Supplicant]]s, or [[Sycophant]]s", ""),
	})
},
"Only appears at high [[infestation]]. See also [[Curios#Throbbing Cocoons Variants]]."
),

}

local AllCurioRoom = { id = "curio_room",

Curio("Eldritch Altar", {"haunted", "unholy"}, "An altar dedicated to unholy abominations. Perhaps a great power lies within.", {
	Interaction("holy_water", {
		Result(1, "remove_negative_quirk", nil, "The holy water purifies the altar!"),
	}),
	Interaction("hand", {
		Result(0.4, "stress", "+25", "A terrifying presence is felt nearby!"),
		Result(0.1, "remove_negative_quirk", nil, "The hero is absolved of a sin."),
		Result(0.5, "nothing", nil, "The altar's purpose is purely decorative."),
	})
}),

}

local AllTreasureRoom = { id = "treasure_room",

Curio("Heirloom Chest (1)", {"treasure"}, "A chest with your family's sigil.", {
	Interaction("skeleton_key", {
		Result(1, "heirloom", "[[Heirloom]] x4", "The key unlocks a hidden compartment!"),
	}),
	Interaction("antivenom", {
		Result(1, "heirloom", "[[Heirloom]] x3", "The antivenom neutralizes a poison trap in a hidden compartment!"),
	}),
	Interaction("hand", {
		Result(0.75, "heirloom", "[[Heirloom]] x2", "The contents are yours!"),
		Result(0.25, "bleed", nil, "It's trapped!"),
		Result(0.25, "blight", nil, "It's trapped!"),
	}),
},
"See also [[Curios#Heirloom Chest Variants]]."
),

Curio("Heirloom Chest (2)", {"treasure"}, "A chest with your family's sigil.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Any loot x3", "The key unlocks a hidden compartment!"),
	}),
	Interaction("shovel", {
		Result(0.667, "loot", "Any loot x2", "The contents are yours!"),
		Result(0.333, "nothing", nil, ""),
	}),
	Interaction("hand", {
		Result(0.5, "loot", "Any loot x2", "The contents are yours!"),
		Result(0.25, "bleed", nil, "It's trapped!"),
		Result(0.25, "blight", nil, "It's trapped!"),
	}),
},
"See also [[Curios#Heirloom Chest Variants]]."
),

Curio("Unlocked Strongbox", {"treasure"}, "A long-forgotten strongbox sits on the cold stone floor, its contents unknown.", {
	Interaction("hand", {
		Result(0.75, "loot", "Any Loot x2", "The contents are yours!"),
		Result(0.25, "blight", nil, "It's trapped!"),
	}),
}),

}

local AllSecretRoom = { id = "secret_room",

Curio("Ancient Artifact", {"treasure"}, "A chest untouched for centuries. There's a locked compartment on the side of it.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "[[Trinkets (Darkest Dungeon)#Enemy Trinkets|Collector Trinket]] or [[Items (Darkest Dungeon)#Puzzling Trapezohedron|Puzzling Trapezohedron]] x3", "The secret compartment contains great treasures!"),
	}),
	Interaction("hand", {
		Result(1, "loot", "Gold/Gems x3", "Someone left behind quite a stash."),
	})
}),

}

local RuinsCorridor = { id = "corridor",

Curio("Alchemy Table", {"ccrave", "knowledge"}, "A partially intact set of experimental equipment.", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Gold/Gems x2", "The herbs disinfect the station, allowing for successful research."),
	}),
	Interaction("torch", {
		Result(1, "torchlight", "Increase [[Light Meter]] to 100", "The torch oil helps create a powerful blazing mixture!"),
	}),
	Interaction("hand", {
		Result(0.5, "blight", nil, "An accident occurs during the experiment."),
		Result(0.25, "loot", "Gold/Gems x1", "New metals are synthesized."),
		Result(0.25, "nothing", nil, "The experiments do not yield any findings."),
	})
}),

Curio("Altar of Light", {"worship"}, "A small holy altar seems out of place against the backdrop of corruption.", {
	Interaction("holy_water", {
		Result(1, "buff", "+30% DMG", "You have curried favor from the gods!"),
	}),
	Interaction("hand", {
		Result(1, "buff", "+20% DMG", ""),
	})
}),

Curio("Bookshelf", {"knowledge"}, "A bookshelf full of old, leather-bound books.", {
	Interaction("hand", {
		Result(0.2, "scouting", nil, "A map is found tucked between the volumes."),
		Result(0.2, "stress", "+15", "The hero reads a most unsettling passage."),
		Result(0.133, "positive_quirk_random", nil, "The knowledge forever changes the hero."),
		Result(0.067, "negative_quirk_random", nil, "The knowledge forever changes the hero."),
		Result(0.2, "journal", nil, ""),
		Result(0.2, "nothing", nil, "The volumes are dull and uninteresting."),
	}),
}),

Curio("Confession Booth", {"worship", "reflective"}, "A forsaken confession booth. It hasn't been used in years.", {
	Interaction("holy_water", {
		Result(1, "reduce_stress", "-30", "The ritual relieves the hero."),
	}),
	Interaction("hand", {
		Result(0.5, "stress", "+15", "The hero's history of sins is too much to bear."),
		Result(0.25, "loot", "Gold/Trinket x6 + Journal Entry", "The booth contains hidden treasure..."),
		Result(0.25, "remove_negative_quirk", nil, "The hero is absolved of a sin."),
	}),
}),


Curio("Decorative Urn", {"haunted", "scrounging"}, "An urn holds ashes of the departed.", {
	Interaction("holy_water", {
		Result(1, "loot", "Gems/Trinket x2 + Gems x2", "The consecrated water dissolves the ashes. Valuables remain!"),
	}),
	Interaction("shovel", {
		Result(1, "negative_quirk", "Guilty Conscience", "What sort of person defiles the dead?"),
	}),
	Interaction("hand", {
		Result(0.444, "loot", "Gems/Trinket x1 + Gems x2", "Sentimental gifts are hidden inside."),
		Result(0.222, "blight", nil, "The hero becomes infected by the ashes."),
		Result(0.074, "disease", "Creeping Cough", "The ashes make the hero cough violently."),
		Result(0.037, "disease_random", nil, "The hero contracts a deadly disease."),
		Result(0.222, "nothing", nil, "The urn's purpose is purely decorative."),
	}),
}),

Curio("Iron Maiden", {"haunted", "torture"}, "A rusty iron maiden stands against the wall, clasped shut.", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Any Loot x2", "The herbs cleanse the maiden, allowing a thorough search."),
	}),
	Interaction("hand", {
		Result(0.4, "loot", "Any Loot x2", "A few treasures are hidden in the iron maiden."),
		Result(0.2, "negative_quirk", "Claustrophobia", ""),
		Result(0.133, "disease", "Tetanus", "The hero inhales foul vapours."),
		Result(0.067, "disease_random", nil, ""),
		Result(0.2, "nothing", nil, ""),
	})
}),

Curio("Locked Display Cabinet", {"treasure", "scrounging"}, "There could be valuables left inside, but this cabinet is locked.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Gold/[[Heirlooms]] x3 + Gold/Gems x2", "Treasures are stashed in the cabinet!"),
	}),
	Interaction("shovel", {
		Result(1, "loot", "Gold/[[Heirlooms]] x2 + Gold/Gems x2", "Smashed the cabinet open..."),
	}),
	Interaction("hand", {
		Result(0.5, "bleed", nil, "It's trapped!"),
		Result(0.5, "blight", nil, "It's trapped!"),
	})
}),

}

local RuinsCurioRoom = { id = "curio_room",

Curio("Holy Fountain", {"fountain", "worship"}, "An ornate fountain of holy purport.", {
	Interaction("holy_water", {
		Result(1, "reduce_stress", "-20, Cure Status Effects, Heal 12 HP", "Divine benefit!"),
	}),
	Interaction("hand", {
		Result(0.5, "reduce_stress", "-10, Cure Status Effects, Heal 5 HP", ""),
		Result(0.5, "loot", "Gold/Gems x2", "Propitiations are found at the bottom of the fountain."),
	})
}),

Curio("Locked Sarcophagus", {"haunted", "reflective"}, "An ornate sarcophagus. It's locked.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Gold/[[Heirlooms]] x2 + Gold/Trinket x1", "The Skeleton Key opens the sarcophagus to reveal its contents."),
	}),
	Interaction("shovel", {
		Result(1, "loot", "Gold/[[Heirlooms]] x1 + Gold/Trinket x1", "Broke into the sarcophagus..."),
	}),
	Interaction("hand", {
		Result(0.5, "bleed", nil, "It's trapped!"),
		Result(0.5, "blight", nil, "It's trapped!"),
	})
}),

Curio("Sarcophagus", {"body", "haunted", "reflective"}, "An ornate sarcophagus. It is slightly ajar.", {
	Interaction("hand", {
		Result(0.6, "loot", "Gold/Heirlooms x2", "Hidden treasures!"),
		Result(0.2, "negative_quirk", "Thanatophobia", "The hero contemplates mortality..."),
		Result(0.2, "nothing", nil, ""),
	})
}),

Curio("Suit of Armor", {"haunted", "reflective"}, "An antique suit of armor stands amidst the ruins.", {
	Interaction("hand", {
		Result(0.75, "buff", "+15% PROT, +10 DODGE", "The armor protects the hero with a knightly aura."),
		Result(0.125, "positive_quirk", "Ruins Adventurer", ""),
		Result(0.125, "positive_quirk", "Ruins Tactician", ""),
	})
}),

}

local RuinsAnywhere = {

Curio("Reliquary", {}, "An ancient looking dusty idol of the Light.", {
	Interaction("hand", {
		Result(1, "holy_relic", nil, "A Holy Relic - the object of the search!"),
	})
},
"Appears during ''Gather'' [[expeditions]]."
),

Curio("Corrupted Altar", {}, "A defaced, blasphemous altar.", {
	Interaction("consecrated_essence", {
		Result(1, "quest_activate", nil, "The altar has been purified!"),
	})
},
"Appears during ''Activate'' [[expeditions]]."
),
}

local WealdCorridor = { id = "corridor",

Curio("Beast Carcass", {"body", "ccrave", "food"}, "Something has recently mutilated this creature...", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Food x2", "The medicinal herbs rid the carcass of any diseases."),
	}),
	Interaction("hand", {
		Result(0.429, "loot", "Food x1", "There is still some meat on these bones."),
		Result(0.19, "disease_random", nil, "Exploring the carcass was not without risk of disease..."),
		Result(0.095, "disease", "Rabies", "Exploring the carcass was not without risk of disease..."),
		Result(0.143, "negative_quirk", "Zoophobia", "The hero is distraught by the sight of the carcass."),
		Result(0.143, "nothing", nil, "The beast has nothing left to offer."),
	})
}),

Curio("Eerie Spiderweb", {}, "A spiderweb with a strange glow to it. There might be something behind it.", {
	Interaction("bandage", {
		Result(1, "loot", "Gold/Gems x2 + Gems/Trinket x1", "The bandages protect the hero's hands during the search."),
	}),
	Interaction("hand", {
		Result(0.4, "loot", "Gold/Gems x1 + Gems/Trinket x1", ""),
		Result(0.1, "negative_quirk", "Slow Reflexes", "The hero is covered in a sticky goo."),
		Result(0.1, "negative_quirk", "Slowdraw", "The hero is covered in a sticky goo."),
		Result(0.4, "nothing", nil, ""),
	})
}),

Curio("Left Luggage", {"treasure", "scrounging"}, "Someone dropped this recently. Probably on the run. It has a lock on it.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Any Loot x3", "The Skeleton Key unlocks a hidden compartment."),
	}),
	Interaction("antivenom", {
		Result(1, "loot", "Any Loot x3", "The Antivenom neutralizes a poison trap in a hidden compartment!"),
	}),
	Interaction("hand", {
		Result(0.5, "loot", "Any Loot x4 + Journal Entry", "The luggage clearly shouldn't have been abandoned. Valuables inside!"),
		Result(0.5, "blight", nil, "It's trapped!"),
	})
}),

Curio("Mummified Remains", {"body", "haunted", "unholy"}, "Ancient remains. The body looks well preserved.", {
	Interaction("bandage", {
		Result(1, "loot", "Gold/Trinkets x2", "A bandage provides protection for a thorough search!"),
	}),
	Interaction("hand", {
		Result(0.4, "loot", "Gold/Trinkets x1", "Treasures are encased within the remains."),
		Result(0.4, "blight", nil, ""),
		Result(0.2, "nothing", nil, ""),
	})
}),

Curio("Old Tree", {"scrounging"}, "This tree has a huge hole in the trunk. Perhaps there's something inside...", {
	Interaction("antivenom", {
		Result(1, "loot", "Any Loot x3", "The antivenom protects against the poisonous sap, allowing a thorough search..."),
	}),
	Interaction("hand", {
		Result(0.5, "loot", "Any Loot x2", "Someone couldn't resist stashing treasures inside."),
		Result(0.25, "blight", nil, "The hero is covered in poisonous sap."),
		Result(0.25, "nothing", nil, "Sometimes a tree is just a tree."),
	})
}),

Curio("Shallow Grave", {"body", "haunted", "scrounging"}, "A grave, dug in haste.", {
	Interaction("shovel", {
		Result(1, "loot", "Gems/Heirlooms x3", "Looks like grave robbing pays off sometimes!"),
	}),
	Interaction("hand", {
		Result(0.5, "blight", nil, "Gravedigging is not the healthiest of professions..."),
		Result(0.5, "disease_random", nil, "Gravedigging is not the healthiest of professions..."),
	})
}),

Curio("Troubling Effigy", {"unholy", "worship"}, "An unsettling effigy erected in service to a mysterious god.", {
	Interaction("holy_water", {
		Result(1, "positive_quirk_random", nil, "The holy water has a powerful effect!"),
	}),
	Interaction("hand", {
		Result(0.188, "positive_quirk_random", nil, "The effigy imbues the hero with energy..."),
		Result(0.188, "negative_quirk_random", nil, "The effigy imbues the hero with energy..."),
		Result(0.188, "bleed", nil, "The effigy lashes out, rejecting the hero!"),
		Result(0.094, "blight", nil, "The effigy lashes out, rejecting the hero!"),
		Result(0.094, "stress", "+15", "The effigy lashes out, rejecting the hero!"),
		Result(0.25, "nothing", nil, "Any power the effigy once had is now lost."),
	})
}),

}

local WealdCurioRoom = { id = "curio_room",

Curio("Ancient Coffin", {"haunted", "body"}, "An old coffin. It is slightly ajar.", {
	Interaction("hand", {
		Result(0.5, "loot", "Gold/Heirloom x2", "The coffin contains hidden treasures."),
		Result(0.083, "positive_quirk", "Weald Adventurer", "Findings in the coffin give the hero insight into the nature of this world."),
		Result(0.083, "positive_quirk", "Weald Explorer", "Findings in the coffin give the hero insight into the nature of this world."),
		Result(0.333, "nothing", nil, "There is nothing of value inside."),
	})
}),

Curio("Pristine Fountain", {"fountain"}, "A beautiful fountain. It looks unaffected by the surrounding chaos.", {
	Interaction("holy_water", {
		Result(1, "reduce_stress", "-30", "The hero consecrates the fountain."),
	}),
	Interaction("hand", {
		Result(1, "reduce_stress", "-20", "The fountain reinvigorates the hero."),
	})
}),

Curio("Traveler's Tent", {"scrounging"}, "Someone has camped here recently.", {
	Interaction("hand", {
		Result(0.375, "loot", "Gold/Supplies x4 + Gold/Heirlooms x4 + Journal Entry", "Someone left valuables inside the tent."),
		Result(0.375, "scouting", nil, "A map of the area is found inside the tent."),
		Result(0.125, "stress", "+25", "The fate of the tent's occupant is found inside..."),
		Result(0.125, "nothing", nil, "Nothing is left inside the tent."),
	})
}),

}

local WealdAnywhere = {

Curio("Chirurgeon's Satchel", {}, "A doctor's toolkit.", {
	Interaction("hand", {
		Result(1, "medicine", nil, "A vial of powerful medicines - the object of your search!"),
	})
},
"Appears during ''Gather'' [[expeditions]]."
),

Curio("Infected Corpse", {}, "A blighted, fattened corpse.", {
	Interaction("potent_salve", {
		Result(1, "quest_activate", nil, "The infected corpse has been cleansed!"),
	})
},
"Appears during ''Activate'' [[expeditions]]."
),

}

local CoveCorridor = { id = "corridor",

Curio("Barnacle Crusted Chest", {"treasure"}, "A treasure chest blanketed in barnacles.", {
	Interaction("shovel", {
		Result(1, "loot", "Any Loot x3", "The shovel makes easy work of the barnacles."),
	}),
	Interaction("hand", {
		Result(0.5, "loot", "Any loot x2", "There's still booty inside!"),
		Result(0.25, "bleed", nil, "The hero received a nasty gash."),
		Result(0.25, "nothing", nil, "Nothing inside."),
	})
}),

Curio("Bas-Relief", {"knowledge", "worship"}, "A puzzlingly ancient sculpture of dizzying implication...", {
	Interaction("shovel", {
		Result(1, "stress", "+100", "The bas-relief is crushed with the shovel. Doesn't feel right..."),
	}),
	Interaction("hand", {
		Result(0.667, "positive_quirk_random", nil, "The message has a lasting impact on the hero..."),
		Result(0.222, "negative_quirk_random", nil, "The message has a lasting impact on the hero..."),
		Result(0.111, "disease_random", nil, ""),
	})
}),

Curio("Brackish Tide Pool", {"drink", "ccrave", "fountain"}, "A pool of water cupped in smooth stone. Its color looks sightly off...", {
	Interaction("antivenom", {
		Result(0.5, "heal", "+5 HP", "The water is purified and cleanses the hero."),
		Result(0.5, "reduce_stress", "-6", "The water is purified and cleanses the hero."),
	}),
	Interaction("hand", {
		Result(0.75, "buff", "+33% Blight, Bleed, Disease, Debuff Resistances", "The hero's resilience is heightened!"),
		Result(0.25, "disease_random", nil, "The water is contaminated..."),
	})
}),

Curio("Eerie Coral", {"knowledge"}, "There is something odd about this coral.", {
	Interaction("medicinal_herbs", {
		Result(1, "remove_negative_quirk", nil, "Cleansing the coral brings out its profound healing qualities."),
	}),
	Interaction("hand", {
		Result(0.5, "reduce_stress", "-10", "This coral is soothing to the mind."),
		Result(0.25, "stress", "+25", "The coral is abrasive and unnerving"),
		Result(0.25, "nothing", nil, "Nothing here after all."),
	})
}),

Curio("Fish Carcass", {"food", "ccrave"}, "A stuffed sea creature has washed ashore. Wonder what it ate...", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Gem/Trinkets x2 + Gem/Gold x1 + Supplies x2", "The gut is cleansed, allowing a safe search of its contents."),
	}),
	Interaction("hand", {
		Result(0.167, "loot", "Gem/Trinkets x1 Gold/Gem x1 + Supply x1", "The fish ate more than its fair share."),
		Result(0.167, "disease", "The Red Plague", "The creature is harbouring a dangerous infection."),
		Result(0.111, "blight", nil, "It's a trap!"),
		Result(0.056, "bleed", nil, "It's a trap!"),
		Result(0.5, "nothing", nil, "Only digested fish inside."),
	})
}),

}

local CoveCurioRoom = { id = "curio_room",

Curio("Fish Idol", {"unholy", "worship"}, "A strange presence is felt near this statue of worship.", {
	Interaction("holy_water", {
		Result(1, "buff", "+18% DMG", "An aura of strength engulfs the hero!"),
	}),
	Interaction("hand", {
		Result(0.5, "debuff", "-25% DMG, -10 ACC", "An evil force strength engulfs the hero!"),
		Result(0.5, "debuff", "-12 DODGE", "An evil force strength engulfs the hero!"),
	})
}),

Curio("Giant Oyster", {"treasure", "scrounging"}, "A live oyster. Who knows what value it hides...", {
	Interaction("shovel", {
		Result(1, "loot", "Gold/Trinkets x3", "The shovel prevents the oyster from closing."),
	}),
	Interaction("dog_treats", {
		Result(1, "buff", "+25 DODGE", "The oyster seems to like these..."),
	}),
	Interaction("hand", {
		Result(0.4, "loot", "Gold/Trinkets x2", "There are treasures hidden inside!"),
		Result(0.4, "bleed", nil, "The oyster slams shut!"),
		Result(0.2, "nothing", nil, "Someone has already cleaned house."),
	})
}),

Curio("Ship's Figurehead", {"reflective"}, "The figurehead emits a marvelous aura.", {
	Interaction("hand", {
		Result(0.667, "reduce_stress", "-25 to -30", "The great artifact inspires the hero!"),
		Result(0.333, "buff", "+20% DMG, +4 SPD", "The great artifact inspires the hero!"),
	})
}),

}

local CoveAnywhere = {

Curio("Shipment Crate", {}, "A massive crate containing some terrible relic from a forgotten corner of the world.", {
	Interaction("hand", {
		Result(1, "ancestors_relic", nil, "The object of your search!"),
	})
},
"Appears during ''Gather'' [[expeditions]]."
),

Curio("Protective Ward", {}, "A stanchion against the spreading corruption.", {
	Interaction("pineal_gland", {
		Result(1, "quest_activate", nil, "The ward is now lit!"),
	})
},
"Appears during ''Activate'' [[expeditions]]."
),

}

local WarrensCorridor = { id = "corridor",

Curio("Dinner Cart", {"body", "drink", "ccrave", "food"}, "A cart of human remains. It looks much like a feeding trough. Disgusting.", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Food x3 + Gold/Trinket x1", "The herbs cleanse the meat, making some of it edible."),
	}),
	Interaction("hand", {
		Result(0.375, "loot", "Food x1 + Gold/Trinket x1", "Some of this meat looks edible..."),
		Result(0.25, "blight", nil, "The meat makes the hero violently ill."),
		Result(0.125, "disease", "The Black Plague", "The swine are not cleanly folk..."),
		Result(0.25, "nothing", nil, "Nothing but rotting bodies."),
	})
}),

Curio("Moonshine Barrel", {"drink", "ccrave", "treasure"}, "A barrel that reeks of powerful liquors.", {
	Interaction("medicinal_herbs", {
		Result(1, "buff", "+30% DMG", "Medicinal herbs purify the brew, and it is ever potent!"),
	}),
	Interaction("hand", {
		Result(0.333, "loot", "Food x1 + Gold/Supplies x1", "The barrel contains stashed treasures."),
		Result(0.333, "blight", nil, "The moonshine is kicked-off making the hero ill."),
		Result(0.111, "negative_quirk", "Tippler", "The hero acquires a taste for this magnificent sauce..."),
		Result(0.222, "nothing", nil, "The barrel is completely empty."),
	})
}),

Curio("Occult Scrawlings", {"knowledge", "unholy"}, "Scrawlings written on what looks like stretched and tanned human flesh...", {
	Interaction("holy_water", {
		Result(1, "debuff", "-20 DODGE", "The holy water hisses and the hero feels... wrong."),
	}),
	Interaction("hand", {
		Result(0.333, "positive_quirk_random", nil, "The scrawling forever changes the hero."),
		Result(0.167, "negative_quirk_random", nil, "The scrawling forever changes the hero."),
		Result(0.25, "stress", "+25", "The sight is too much for the hero to bear."),
		Result(0.25, "nothing", nil, "The scrawlings are dull and uninteresting."),
	})
}),

Curio("Pile of Bones", {"body", "haunted", "ccrave", "unholy"}, "All that's left of a previous adventurer, perhaps.", {
	Interaction("holy_water", {
		Result(1, "loot", "Any Loot x2", "The pile is purified, allowing a thorough search!"),
	}),
	Interaction("hand", {
		Result(0.25, "loot", "Any Loot x2", "The bones house some supplies."),
		Result(0.25, "negative_quirk", "Bloodthirsty", "The hero becomes fascinated with the remains..."),
		Result(0.25, "disease_random", nil, "The hero is infected by the rotten pile."),
		Result(0.25, "nothing", nil, "Nothing is found amongst the remains."),
	})
}),

Curio("Pile of Scrolls", {"knowledge"}, "A bunch of scrolls. The cursive is sloppy and difficult to read.", {
	Interaction("torch", {
		Result(1, "remove_negative_quirk", nil, "The scrolls are full of evil writings. Burning them is a weight off the hero's shoulders..."),
	}),
	Interaction("hand", {
		Result(0.286, "scouting", nil, "The scrolls are a well-rendered map of the road ahead..."),
		Result(0.143, "stress", "+15", "The scrolls contain hideous portents."),
		Result(0.143, "journal", nil, ""),
		Result(0.095, "positive_quirk_random", nil, "The scrolls forever change the hero."),
		Result(0.048, "negative_quirk_random", nil, "The scrolls forever change the hero."),
		Result(0.286, "nothing", nil, "The scrolls are merely records of dull transactions..."),
	})
}),

Curio("Rack of Blades", {"scrounging"}, "A rack of dulled, rusty knives. They are covered in fresh blood.", {
	Interaction("bandage", {
		Result(1, "loot", "Gold/Gems x2 + Food x1", "The bandage protects the hero's hands during the search."),
	}),
	Interaction("hand", {
		Result(0.4, "loot", "Gold/Gems x1 + Food x1", "Extra supplies are found amongst the knives."),
		Result(0.4, "bleed", nil, "The hero receives a nasty gash."),
		Result(0.2, "nothing", nil, "Nothing useful here."),
	})
}),

}

local WarrensCurioRoom = { id = "curio_room",

Curio("Bone Altar", {"unholy", "worship"}, "A dark altar with skulls prominently on display. A strange power can be felt in its presence.", {
	Interaction("hand", {
		Result(1, "buff", "+15% DMG, +10 ACC, +5% CRT, Cure Status Effects", "The altar infuses the hero with great power."),
	})
}),

Curio("Makeshift Dining Table", {"drink", "food"}, "An oddly assembled dining table. There might still be food scraps around.", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Food x2 + Gold/Supplies x1", "The herbs kill any diseases harbored in the food."),
	}),
	Interaction("hand", {
		Result(0.25, "loot", "Food x1 + Gold/Supplies x1", "The table contains leftovers from a previous meal."),
		Result(0.25, "blight", nil, ""),
		Result(0.25, "disease", "Tapeworm", "The meat is not fully cooked..."),
		Result(0.25, "nothing", nil, ""),
	}),
}),

Curio("Sacrificial Stone", {"unholy", "worship"}, "A stone used for ancient, barbaric rituals.", {
	Interaction("hand", {
		Result(0.5, "stress", "+50", "The hero is deeply disturbed."),
		Result(0.25, "remove_negative_quirk", nil, "A sinful behaviour is vanquished."),
		Result(0.125, "positive_quirk", "Warrens Explorer", "The stone's carvings give great insight into these Warrens..."),
		Result(0.125, "positive_quirk", "Warrens Scrounger", "The stone's carvings give great insight into these Warrens..."),
	}),
}),

}

local WarrensAnywhere = {

Curio("Foodstuff Crate", {}, "The crate still bears the faded sigil of your family.", {
	Interaction("hand", {
		Result(1, "grain_sack", nil, "A sack of uneaten grain - the object of your search!"),
	}),
},
"Appears during ''Gather'' [[expeditions]]."
),

Curio("Animalistic Shrine", {}, "The object of beast-man worship.", {
	Interaction("pick_axe", {
		Result(1, "quest_activate", nil, "The shrine has been decimated!"),
	}),
},
"Appears during ''Activate'' [[expeditions]]."
),

}


local CourtyardCorridor = { id = "corridor",

Curio("Pile of Strange Bones", {"haunted", "knowledge", "scrounging", "unholy"}, "A heap of peculiar bones and dusty sinew litters the floor.", {
	Interaction("bandage", {
		Result(0.5, "loot", "Any Loot x1", "Cloth is used to protect fragile flesh against the barbs and mandibles."),
		Result(0.5, "blood", "[[The Blood]]", "Cloth is used to protect fragile flesh against the barbs and mandibles."),
	}),
	Interaction("blood", {
		Result(1, "summon", "[[Supplicant (Darkest Dungeon)|Supplicant]], [[Sycophant]], and [[Esquire]]", ""),
	}),
	Interaction("hand", {
		Result(0.5, "bleed", nil, "An insectoid mandible pierces the hero's skin!"),
		Result(0.2, "loot", "Any Loot x2 + 16.7% [[The Blood]]", "Baubles and other items of value are found in the grisly remains!"),
		Result(0.1, "crimson_curse", nil, "Your blood is tainted with a strange infection!"),
		Result(0.2, "nothing", nil, "These remains hold no danger nor anything of value either."),
	}),
}),

}

local CourtyardAnywhere = {

Curio("Bloodflowers", {"knowledge", "scrounging"}, "The soil is soaked through with half-clotted blood which seemingly feeds these vital blooms.", {
	Interaction("shovel", {
		Result(1, "loot", "Heirlooms x2 + Any Loot x1", "Digging reveals loot!"),
	}),
	Interaction("holy_water", {
		Result(1, "stress", "+15", "The wilting gives off a noxious odour!"),
	}),
	Interaction("blood", {
		Result(1, "nothing", nil, "The flowers surge with growth! But the blood invites no other occurence."),
	}),
	Interaction("hand", {
		Result(0.385, "stress", "+15", "The blossoms reek of death, pestilence and unfathomable nightmares!"),
		Result(0.231, "scouting", nil, "A map is nestled between the thorns and blossoms!"),
		Result(0.153, "loot", "Any Loot x2 + 16.7% [[The Blood]]", "The potting soil reveals its treasure!"),
		Result(0.051, "disease", "Tetanus", "Thorns hook into the flesh, a cloying sap seeps into the hero's blood!"),
		Result(0.025, "disease_random", nil, ""),
		Result(0.153, "nothing", nil, "Apparently these ghoulish flowers are harmless."),
	}),
}),

Curio("Damned Fountain", {"ccrave", "drink", "fountain", "haunted", "unholy"}, "A bubbling fountain spews crimson ichor from some damnable source.", {
	Interaction("holy_water", {
		Result(1, "reduce_stress", "-30", "The purified liquid offers a surprising boon!"),
	}),
	Interaction("torch", {
		Result(1, "stress", "+5", "Burning the blood stings the nostrils and turns the stomach."),
	}),
	Interaction("hand", {
		Result(0.6, "bleed", nil, "The hero's scars weep open when bathed in the crimson fluid!"),
		Result(0.2, "crimson_curse", nil, "This bloody artifact invites ailment!"),
		Result(0.2, "loot", "Any Loot x2 + 16.7% Bleed", "Treasure lies in the gore-filled basin!"),
	}),
}),

Curio("Disturbing Diversion", {"haunted", "reflective", "scrounging", "torture", "unholy"}, "Mouldering evidence of a society's depravity.", {
	Interaction("shovel", {
		Result(1, "heirloom", "[[Heirlooms]] x3", "What sadist put treasure in its skull?"),
	}),
	Interaction("hand", {
		Result(0.4, "stress", "+25", "You picture debauched and bloody games..."),
		Result(0.15, "positive_quirk_random", nil, "Suppressed desires awaken!"),
		Result(0.15, "negative_quirk_random", nil, "Suppressed desires awaken!"),
		Result(0.1, "loot", "Any Loot x2 + 16.7% [[The Blood]] x2", "Wagers long forgotten."),
		Result(0.2, "nothing", nil, "The remains yield nothing."),
	}),
}),

Curio("Forgotten Delicacies", {"body", "ccrave", "food", "haunted", "unholy"}, "An anachronistic mixture of both rotted and fresh victuals adorn the cart.", {
	Interaction("medicinal_herbs", {
		Result(1, "loot", "Food x2 + Gold/Supplies x1", "Precise use of herbs purifies the tainted remains."),
	}),
	Interaction("hand", {
		Result(0.2, "loot", "Gold/Supplies x4 + Supplies x1 + 25% [[The Blood]]", "There are valuables scattered about the repast."),
		Result(0.2, "negative_quirk", "Stress Eater", "What a peculiar flavour..."),
		Result(0.2, "blight", nil, "It is tainted!"),
		Result(0.133, "crimson_curse", nil, "There is nothing but rot inside the seemingly fresh morsels!"),
		Result(0.067, "disease_random", nil, "There is nothing but rot inside the seemingly fresh morsels!"),
		Result(0.2, "nothing", nil, "There remains nothing worthy of your time."),
	}),
}),

Curio("Hooded Shrew", {"haunted", "unholy"}, "A mysterious figure, not fully human, not fully insect, kneels here on the ground.", {
	Interaction("blood", {
		Result(1, "loot", "(non-set) [[Trinkets (Darkest Dungeon)|Trinkets]] x2", "Blood for treasure!"),
	}),
	Interaction("hand", {
		Result(0.428, "stress", "+15", "The urchin's arcane mutterings stir deep terror within!"),
		Result(0.285, "loot", "Any Loot x1", "The shrew seems oblivious to the hero's pilfering."),
		Result(0.076, "disease_random", nil, "The shrew's filthy grasp is like iron and its nails rake the hero!"),
		Result(0.142, "nothing", nil, "The supplicant does not seem to notice the hero."),
	}),
}),

Curio("Throbbing Cocoons", {"ccrave", "knowledge", "scrounging"}, "Shifting and bulging organisms hide behind translucent walls.", {
	Interaction("torch", {
		Result(1, "reduce_stress", "-30", "Sweet relief as the eggs turn to ash."),
	}),
	Interaction("hand", {
		Result(0.75, "summon", "[[Supplicant (Darkest Dungeon)|Supplicant]], [[Sycophant]], and [[Esquire]]", "Gestating creatures burst forth from the eggs!"),
		Result(0.125, "loot", "Any Loot x3 + 16.7% [[The Blood]]", "Valuables found beneath the eggs!"),
		Result(0.125, "nothing", nil, "Disgusting viscera... and not much else."),
	}),
},
"See also [[Curios#Throbbing Cocoons Variants]]."
),

Curio("Thronging Hive", {"ccrave", "knowledge", "scrounging"}, "The hive is twisted and unnatural - the work of cursed vermin.", {
	Interaction("torch", {
		Result(1, "loot", "Any Loot x3 + 16.7% Blood", "The vermin sizzle and pop as the hive burns to ash."),
	}),
	Interaction("hand", {
		Result(0.75, "loot", "Any Loot x2 + 20% Blood", "The hive holds valuables!"),
		Result(0.25, "bleed", nil, "The hive's inhabitants sting and bite the hero's exposed flesh!"),
	}),
}),

Curio("Wine Crate", {"ccrave", "drink", "treasure"}, "You can see that some of the bottles are still intact.", {
	Interaction("shovel", {
		Result(1, "firewood", "[[Firewood]]", "Smashing the bottles reveals treasure!"),
	}),
	Interaction("antivenom", {
		Result(1, "reduce_stress", "-30", "A pleasant vintage!"),
	}),
	Interaction("hand", {
		Result(0.417, "loot", "[[The Blood]] (33.3%) x2 + Any Loot x1 + Gold/Supplies x4", "There is loot in the broken glass!"),
		Result(0.167, "crimson_curse", nil, "What terrible fortune!"),
		Result(0.167, "negative_quirk", "Tippler", "A sip uncorks a disturbing new habit!"),
		Result(0.083, "scouting", nil, "You find a map in an empty bottle!"),
		Result(0.083, "bleed", nil, "Take more care sorting through broken glass!"),
		Result(0.083, "nothing", nil, "Nothing but broken glass and wood splinters."),
	}),
}),

Curio("Wizened Shrew", {"haunted", "unholy"}, "This appears to be an elderly but shunned member of this damned court.", {
	Interaction("blood", {
		Result(1, "loot", "(non-set) [[Trinkets (Darkest Dungeon)|Trinkets]] x3", "From a hidden fold, the shrew offers up a rare treasure!"),
	}),
	Interaction("hand", {
		Result(0.333, "scouting", nil, "A greasy vellum is proffered to the hero."),
		Result(0.167, "disease_random", nil, "The shrew's filthy grasp is like iron and its nails rake the hero!"),
		Result(0.333, "nothing", nil, "The shrew performs a strange ritual, but the results seem positive!"),
		Result(0.167, "nothing", nil, "The supplicant is incoherent and penniless. Harmless."),
	}),
}),

Curio("Winemaker's Reserve", {}, "Bottles of The Blood disguised as wine.", {
	Interaction("hand", {
		Result(1, "blood", "[[The Blood]] x3-5", "The object of your search!"),
	}),
},
"Only appears during ''Gather the Blood'' [[expeditions]]."
),

}

local CourtyardTreasureRoom = { id = "treasure_room",

Curio("Lost Treasure Box", {}, "This chest must hold some kind of loot.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Heirlooms x2 + Any Loot x1", "You are certain to put this to good use!"),
	}),
	Interaction("hand", {
		Result(1, "loot", "Any loot x1 + (non-set) Trinket x2 + Gems x1", "You are certain to put this to good use!"),
	}),
}),

Curio("Trinket Chest", {}, nil, {
	Interaction("skeleton_key", {
		Result(1, "loot", "Heirlooms x2 + Any Loot x1", ""),
	}),
	Interaction("hand", {
		Result(1, "loot", "[[Trinkets (Darkest Dungeon)|#Trinket Sets|Set Trinket]] x1", ""),
	}),
},
"Only appears during the main [[Courtyard]] campaign [[expeditions]]."
),

}

local FarmsteadCurioRoom = { id = "curio_room",

Curio("Corrupted Harvest", {}, "Take up the axe. Blow off some steam.", {
	Interaction("hand", {
		Result(1, "reduce_stress", "-60 (Party)", ""),
	}),
}),

Curio("Fresh Harvest", {}, "Tantalizing provisions to renew a body.", {
	Interaction("hand", {
		Result(1, "heal", "90% of MAX HP", ""),
	}),
}),

Curio("Gleaming Shards", {}, "Glittering crystals spill onto the ground.", {
	Interaction("hand", {
		Result(1, "shards", "[[Comet Shards]] x5 to 15", ""),
	}),
}),

Curio("Miller's Hearth", {}, "The fireplace is slowly coming apart but looks functional.", {
	Interaction("hand", {
		Result(1, "firewood", "[[Camping|Camp]]", ""),
	}),
}),

Curio("Plentiful Bounty", {}, "Tantalizing provisions to renew our energies.", {
	Interaction("hand", {
		Result(1, "heal", "65% of MAX HP (Party)", ""),
	}),
}),

Curio("Rotted Fare", {}, "Take up the hatchet. Blow off some steam.", {
	Interaction("hand", {
		Result(1, "reduce_stress", "-100", ""),
	}),
}),

Curio("Stockpile", {}, "Useful supplies for this harrowing journey.", {
	Interaction("skeleton_key", {
		Result(1, "loot", "Food x6-12 + Any Supplies + Trinket", "Opens a hidden compartment!"),
	}),
	Interaction("hand", {
		Result(0.667, "loot", "Laudanum/Medicinal Herbs/Food", ""),
		Result(0.333, "nothing", nil, ""),
	}),
}),

Curio("Mildred", {}, "This anguished creature does not seem hostile, yet.", {
	Interaction("hand", {
		Result(1, "loot", "[[Trinkets (Darkest Dungeon)|Trinket]]: Mildred's Locket (First encounter only)<br>Any Trinket/Shards (Subsequent encounters)", ""),
	}),
}),

}

-- END CURIO DEFINITIONS

local All = { id = "all", AllCorridor, AllCurioRoom, AllTreasureRoom, AllSecretRoom }
local Ruins = { id = "ruins", RuinsCorridor, RuinsCurioRoom, RuinsAnywhere }
local Weald = { id = "weald", WealdCorridor, WealdCurioRoom, WealdAnywhere }
local Cove = { id = "cove", CoveCorridor, CoveCurioRoom, CoveAnywhere }
local Warrens = { id = "warrens", WarrensCorridor, WarrensCurioRoom, WarrensAnywhere }
local Courtyard = { id = "courtyard", CourtyardCorridor, CourtyardAnywhere, CourtyardTreasureRoom }
local Farmstead = { id = "farmstead", FarmsteadCurioRoom }

local Curios = {
	All,
	Ruins,
	Weald,
	Cove,
	Warrens,
	Courtyard,
	Farmstead,
}


return {
	CurioTypes=CurioTypes,
	Dungeons=Dungeons,
	Locations=Locations,
	Items=Items,
	ResultTypes=ResultTypes,
	Curios=Curios,
}