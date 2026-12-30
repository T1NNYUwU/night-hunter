--!strict
-- Shop items, bought with coins during the day and used at night. Shared so the HUD and the
-- server agree on names, prices and keys. Effects live on the server (Economy.luau).

export type Item = { name: string, price: number, max: number, desc: string }

local Items = {
	order = { "decoy", "battery", "adrenaline" },
	list = {
		decoy = {
			name = "นาฬิกาปลุก",
			price = 20,
			max = 3,
			desc = "โยนไปข้างหน้า มันจะดังตรงที่ตก แล้วปีศาจจะไปดู",
		},
		battery = {
			name = "แบตเตอรี่",
			price = 10,
			max = 3,
			desc = "เติมแบตไฟฉายจนเต็ม ใช้ไม่ได้ถ้าแบตยังเต็มอยู่",
		},
		adrenaline = {
			name = "อะดรีนาลีน",
			price = 25,
			max = 2,
			desc = "หายเหนื่อยทันที แล้ววิ่งเร็วโดยไม่เหนื่อย 6 วินาที",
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
