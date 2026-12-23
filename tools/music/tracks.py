"""What each piece is for. entry: the bar (counted from 0) where a race drops the needle when the piece opens quietly."""
TRACKS = {
 'theme': dict(role='opening'), 'home': dict(role='home'), 'garage': dict(role='garage'), 'replay': dict(role='replay'), 'victory': dict(role='victory'), 'results': dict(role='results'), 'defeat': dict(role='defeat'), 'countdown': dict(role='countdown'),
 'akagane_a': dict(role='race', maps=['akagane'], stems=True, entry=16), 'akagane_b': dict(role='race', maps=['akagane'], stems=True, entry=6),
 'shinko_a': dict(role='race', maps=['shinko'], stems=True), 'shinko_b': dict(role='race', maps=['shinko'], stems=True, entry=4),
 'amalfa_a': dict(role='race', maps=['amalfa'], stems=True, entry=4), 'amalfa_b': dict(role='race', maps=['amalfa'], stems=True, entry=4),
 'nordlys_a': dict(role='race', maps=['nordhavn'], stems=True, entry=8), 'nordlys_b': dict(role='race', maps=['nordhavn'], stems=True, entry=4),
}
