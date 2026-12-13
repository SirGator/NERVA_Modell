"""Numerical checks for the learning side, run explicitly with CPU PyTorch."""
from dataclasses import replace
import unittest

import torch

from . import adapt, data, discourse, network, lexical_test


class Learning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.rows = [discourse.narrative("train",i) for i in range(10)]
        # Match the initial word-learning experiment, before discourse lessons.
        cls.vocab = network.lexicon([data.example("train",i) for i in range(500)])
        # Ensure all rare answer function words in these small fixtures are available.
        fixed = {w for row in cls.rows for w in data.words(row.answer)
                 if not (w.startswith("Z") and len(w)==6)}
        cls.vocab += sorted(fixed-set(cls.vocab))
        torch.manual_seed(11)
        cls.model = network.Network(len(cls.vocab),reference=True)
        cls.payload = dict(vocabulary=cls.vocab,weights={k:t.tolist() for k,t in cls.model.state_dict().items()})

    def test_inference_tensorization_cannot_see_answer(self):
        a,b = network.tensorize(self.rows,self.vocab)
        x,y = network.tensorize([replace(r,answer="falsche Antwort") for r in self.rows],self.vocab)
        self.assertEqual(b,y)
        self.assertEqual(a[-1].shape,(10,0))
        for t,u in zip(a,x,strict=True):
            self.assertTrue(torch.equal(t,u))

    def test_read_and_decoder_preserve_mass(self):
        batch,_ = network.tensorize(self.rows,self.vocab)
        for hard in (False,True):
            for mode in ("full","empty","direct","local","swap","one","blind"):
                state = self.model.read(*batch[:3],mode,hard)
                m = state[-2]
                self.assertGreaterEqual(m.min().item(),-1e-6)
                self.assertLessEqual(m.sum(-1).max().item(),1.00001)
                p,_ = self.model.emit_words(state,batch[0].new_full((len(self.rows),3),network.BOS),mode,hard)
                self.assertTrue(torch.allclose(p.sum(-1),torch.ones_like(p[:,:,0]),atol=1e-6))
                self.assertEqual(p[:,:,:3].count_nonzero().item(),0)
                if hard:
                    self.assertTrue(torch.equal(m,m.round()))

    def test_loss_reaches_the_contact(self):
        batch,_ = network.tensorize(self.rows,self.vocab,True)
        loss = self.model.loss(batch)
        self.assertTrue(torch.isfinite(loss))
        grads = torch.autograd.grad(loss,[self.model.topic.weight,self.model.refer.weight])
        for g in grads:
            self.assertTrue(torch.isfinite(g).all())
            self.assertGreater(g.abs().sum().item(),0.)

    def test_padding_does_not_change_readout(self):
        first,_ = network.tensorize(self.rows[:1],self.vocab)
        batch,_ = network.tensorize(self.rows,self.vocab)
        a = self.model.read(*first[:3])
        b = self.model.read(*batch[:3])
        self.assertTrue(torch.allclose(a[0][0],b[0][0],atol=1e-6))
        n = a[-2].shape[-1]
        self.assertTrue(torch.allclose(a[-2][0],b[-2][0,:n,:n],atol=1e-6))

    def test_paired_rare_verbs_have_same_feature_stream_before_learning(self):
        pair = lexical_test.meaning("new_test",3)
        (xs,addr,_,_),_ = network.tensorize(pair,self.vocab)
        self.assertTrue(torch.equal(xs[0],xs[1]))
        self.assertTrue(torch.equal(addr[0],addr[1]))
        (patched,_,_,_),_ = adapt.extended_tensor(pair,self.vocab,["behält","hinterlegt"])
        self.assertEqual(int((patched[0]!=patched[1]).sum()),1)

    def test_extension_preserves_base_and_all_previous_vectors(self):
        rows = [r for i in range(2) for r in lexical_test.meaning("new_train",i)]
        base = dict(self.payload,extension={"Zuvor":[0.125]*16})
        patched,_ = adapt.fit(base,rows,only=["behält","hinterlegt"],steps=2)
        self.assertIs(base["weights"],patched["weights"])
        self.assertEqual(patched["extension"]["Zuvor"],base["extension"]["Zuvor"])
        self.assertEqual(set(patched["extension"]),{"Zuvor","behält","hinterlegt"})
        self.assertEqual(adapt.predict(base,self.rows),adapt.predict(patched,self.rows))
        with self.assertRaises(ValueError):
            adapt.fit(patched,rows,only=["behält"],steps=1)

    def test_teacher_cannot_replace_known_vectors(self):
        with self.assertRaises(ValueError):
            adapt.fit(self.payload,self.rows,only=["ist"],steps=1)
