--!strict
-- Shop items, bought with coins during the day and used at night. Shared so the HUD and the
-- server agree on names, prices and keys. Effects live on the server (Economy.luau).

export type Item = { name: string, price: number, max: number, desc: string }

local Items = {
	order = { "decoy", "battery", "adrenaline" },
	list = {
		decoy = {
			name = "Noise Maker",
			price = 20,
			max = 3,
			desc = "An alarm clock: throw it ahead of you and it rings where it lands. The hunter goes to check.",
		},
		battery = {
			name = "Battery",
			price = 10,
			max = 3,
			desc = "Refills your flashlight. Not usable while it is full.",
		},
		adrenaline = {
			name = "Adrenaline",
			price = 25,
			max = 2,
			desc = "Refills your stamina, then 6 seconds of fast running that costs none.",
		},
	} :: { [string]: Item },
}

-- Coins paid out by the server.
Items.REWARD = {
	crate = 10,
	fuse = 12,
	key = 15,
	relic = 12,
	nightSurvived = 15,
}

Items.ADRENALINE_SECONDS = 6
Items.ADRENALINE_SPEED = 28
Items.DECOY_RING_SECONDS = 4

return Items
