import unittest
from contact import *
def flat(y=0,wide=2):return Ground(slab(0,0,wide,wide,y))
def rotated_slab(angle):
    t=slab(0,0,1,.1,0); c,s=np.cos(angle),np.sin(angle)
    u=t[:,:,[0,2]]@np.array([[c,-s],[s,c]])
    t[:,:,0]=u[:,:,0];t[:,:,2]=u[:,:,1];return t

class Contact(unittest.TestCase):
    def test_flat(self):
        d=contact(slab(0,0,.4,.6,0),[0,0,0],flat())
        self.assertAlmostEqual(d['contactAreaSumM2'],.24,8)
        self.assertAlmostEqual(d['referencePointHullMarginM'],.20,8)
        self.assertEqual(d['classification'],'GEOMETRIC_CONTACT_ONLY')
    def test_overlapping_ground_fails_closed(self):
        t=slab(0,0,1,1,0)
        ground=Ground(np.concatenate([t,t]))
        self.assertEqual(contact(t,[0,0,0],ground)['classification'],'UNKNOWN_OVERLAPPING_TERRAIN')
    def test_float(self):
        d=contact(slab(0,0,.4,.6,0),[0,.015,0],flat())
        self.assertAlmostEqual(d['maxGapBaseM'],.015,8)
        self.assertIsNone(d['referencePointHullMarginM'])
    def test_burial(self):
        d=contact(slab(0,0,.4,.6,0),[0,-.012,0],flat())
        self.assertAlmostEqual(d['maxPenetrationAnyDownfaceM'],.012,8)
        self.assertEqual(d['classification'],'PENETRATION_AT_COMPARISON_TOLERANCE')
    def test_outside_is_not_contact(self):
        d=contact(slab(0,0,.6,.6,0),[.75,0,0],flat(wide=1))
        self.assertGreater(d['uncoveredBaseM2'],.30)
        self.assertEqual(d['classification'],'UNKNOWN_PARTIAL_BASE_COVERAGE')
    def test_wrong_winding_is_not_contact(self):
        d=contact(slab(0,0,.4,.6,0)[:,::-1,:],[0,0,0],flat())
        self.assertEqual(d['classification'],'UNKNOWN_NO_DOWNWARD_SURFACE')
    def test_tolerance_boundary(self):
        a=slab(0,0,.4,.6,0)
        self.assertEqual(contact(a,[0,-.005,0],flat())['classification'],'GEOMETRIC_CONTACT_ONLY')
        self.assertEqual(contact(a,[0,-.0051,0],flat())['classification'],'PENETRATION_AT_COMPARISON_TOLERANCE')
    def test_hull_wrong_reference(self):
        d=contact(slab(0,0,.5,.5,0),[0,0,0],flat(),reference_xz=(.3,.6))
        self.assertLess(d['referencePointHullMarginM'],0)
    def test_array_reference_matches_tuple(self):
        model=slab(0,0,.5,.5,0)
        g=flat()
        a=contact(model,[0,0,0],g,reference_xz=np.array([.3,.6]))
        b=contact(model,[0,0,0],g,reference_xz=(.3,.6))
        self.assertEqual(a,b)
    def test_aabb_false_penetration(self):
        # Triangle hill in the bounding-box corner, outside the rotated rectangular footprint.
        t=rotated_slab(np.pi/4); q=.25
        post=slab(q,q,.09,.09,.12)
        a=slab(0,0,2,2,0)
        g=Ground(np.concatenate([post,a])) # Overlapping layers for this negative-control only; sampler starts on hill.
        old=legacy(t,[0,0,0],g); new=contact(t,[0,0,0],g)
        self.assertGreater(old['penetrationM'],.11)
        self.assertEqual(new['maxPenetrationAnyDownfaceM'],0)
    def test_exact_resolves_ninth_grid_alias(self):
        # Central high vertex between points of the preceding 81-sample grid. TIN has disjoint interiors.
        lo=-.5;hi=.5; left=.143; right=.17
        parts=[]
        for a,b,c,d in [(lo,left,lo,hi),(right,hi,lo,hi),(left,right,lo,left),(left,right,right,hi)]:
            parts.append(slab((a+b)/2,(c+d)/2,b-a,d-c,0))
        top=np.array([.155,.1,.155])
        base=np.array([[left,0,left],[right,0,left],[right,0,right],[left,0,right]])
        parts.extend(np.array([[a,b,top]]) for a,b in zip(base,np.roll(base,-1,axis=0)))
        g=Ground(np.concatenate(parts));t=slab(0,0,1,1,0)
        a=legacy(t,[0,0,0],g);b=contact(t,[0,0,0],g)
        self.assertAlmostEqual(a['penetrationM'],0)
        self.assertAlmostEqual(b['maxPenetrationAnyDownfaceM'],.1)
    def test_raised_unselected_face(self):
        a=np.concatenate([slab(0,0,.4,.6,0),slab(0,0,.2,.2,.05)])
        d=contact(a,[0,0,0],flat())
        self.assertEqual(d['maxGapBaseM'],0)
        self.assertAlmostEqual(d['contactAreaSumM2'],.24,8)
    def test_synthetic_support_bottom_varies(self):
        t=slab(0,0,1,1,0); t[:,:,1]=.06*t[:,:,0]
        d=contact(slab(0,0,.4,.6,0),[0,0,0],Ground(t))
        self.assertAlmostEqual(d['maxPenetrationAnyDownfaceM'],.012,8)
        self.assertAlmostEqual(d['maxGapBaseM'],.012,8)
if __name__=='__main__':unittest.main(verbosity=2)
