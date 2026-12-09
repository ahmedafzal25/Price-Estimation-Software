import unittest
from box_pricing import estimate, rates, totals

def sample():
    return dict(quantity=1000,up=2,gsm=300,sheet_w=12.,sheet_l=16.,print_w=12.,print_l=16.,
        machine="Print Size",material="Bleached Card",foil=(0.,0.),emboss=(0.,0.),
        deboss=(0.,0.),uv=(0.,0.),cmyk=4,pantone=0,metallic=0,inside="None",outside="None",
        tape=0,packing=0,making=0,flute="L1",corrugation="None",window="None",window_size=(0.,0.),
        misc=100,include_misc=False,markup=10,component="Box")

class PricingTests(unittest.TestCase):
    def test_standard_quote(self):
        p=estimate(sample(),rates())
        self.assertEqual(p["print_sheets"],675)
        self.assertEqual(p["lamination_sheets"],600)
        self.assertEqual(p["material"]["CTP plates"],1000)
        self.assertEqual(p["labour"]["CMYK printing"],2400)
        self.assertEqual(p["misc"],0)
        self.assertAlmostEqual(totals([p],10)[-1],totals([p],10)[-2]*1.1)

    def test_rigid_components_and_misc(self):
        d=sample()
        d["include_misc"]=True
        p=estimate(d,rates(),True)
        self.assertEqual(p["misc"],100)
        self.assertAlmostEqual(totals([p,p],10)[-1],2*totals([p],10)[-1])

    def test_machine_alias(self):
        d=sample()
        d.update(print_w=19.,print_l=27.)
        self.assertEqual(estimate(d,rates())["machine"]["Machine_size"],"20x29")

    def test_invalid_inputs(self):
        for changes in [dict(sheet_w=0),dict(quantity=50000),dict(foil=(2,0))]:
            d=sample()
            d.update(changes)
            with self.assertRaises(ValueError):
                estimate(d,rates())

if __name__ == "__main__":
    unittest.main()
