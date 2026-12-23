"""Pretend TMS for practice and tests. It only records what would be saved."""


class FakeTMS:
    def __init__(self):
        self.writes = []

    def check_pincode(self, pincode):
        return {"serviceable": len(pincode) == 6}

    def __getattr__(self, name):
        # reattempt, update_address, opt_out ... are all just recorded
        def record(*args):
            self.writes.append((name, args))
        return record
