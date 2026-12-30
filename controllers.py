"""Controllers for the BOPTEST multizone_office_simple_air test case.

baseline : no overrides -> BOPTEST's embedded rule-based control.
anukul   : the Anukul decision layer (Sense -> Decide -> Act), see AnukulController.
"""
ZONES = ['cor', 'eas', 'nor', 'sou', 'wes']
ZN = {'cor': 'Cor', 'eas': 'Eas', 'nor': 'Nor', 'sou': 'Sou', 'wes': 'Wes'}


class Baseline:
    forecast_points = []
    horizon = 0

    def compute(self, y, fc):
        return {}

    def log_row(self, y, u):
        from anukul_controller import AnukulController
        return AnukulController.log_row(self, y, u)


class FairBaseline(Baseline):
    """Normal controls, but with a fixed fresh-air minimum during office hours, sized so the
    building also meets the CO2 limit (what a code-compliant BMS does: fixed outdoor air for
    full design occupancy). When outside air is cooler than return air, the BMS's own
    economiser is left alone."""
    K = 273.15

    def __init__(self, f):
        self.f = f

    def compute(self, y, fc):
        tod = y['time'] % 86400
        occ = 6 * 3600 <= tod < 19 * 3600
        hot = (y['weaSta_reaWeaTDryBul_y'] - self.K) > (y['hvac_reaAhu_TRet_y'] - self.K) + 1.0
        if occ and hot:
            return {'hvac_oveAhu_yOA_u': self.f, 'hvac_oveAhu_yOA_activate': 1}
        return {'hvac_oveAhu_yOA_activate': 0}


def make(name):
    if name.startswith('fair'):
        return FairBaseline(float(name.split(':')[1]) if ':' in name else 0.37)
    if name == 'baseline':
        return Baseline()
    if name.startswith('anukul'):
        from anukul_controller import AnukulController
        return AnukulController(name.split(':', 1)[1] if ':' in name else None)
    raise ValueError(name)
