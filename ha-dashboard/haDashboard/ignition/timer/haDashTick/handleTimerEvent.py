def handleTimerEvent():
	"""Reads what Home Assistant sent and keeps the link alive. All the code is in haDash.link."""
	haDash.link.tick()
