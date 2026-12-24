# The openings of each wall: s0, s1, bottom, top as read on the elevations (refined on the laser), head, use, depth of the wall
# head: flat, seg (low arch), round, point. use: door, glazed, window, open, blind
O=lambda s0,s1,z0,z1,head,use,T=.7,**k:dict(s0=s0,s1=s1,z0=z0,z1=z1,head=head,use=use,T=T,**k)
OUV=dict(
 estO=[O(.37,1.77,-1.62,1.38,'seg','door',1.2),O(3.27,3.55,-.75,.4,'round','open',.5),
  O(5.92,8.12,-1.17,1.72,'round','tracery',.62,ring=.22),O(9.05,11.38,-1.86,1.68,'round','porch',1.28,ring=.25),O(12.18,14.42,-1.17,1.64,'round','tracery',.62,ring=.22),O(16.15,18.45,-1.9,1.32,'round','porch',1.5,ring=.25),
  O(1.0,1.2,4.12,4.7,'flat','blind',.12),O(2.33,2.48,4.1,5.05,'flat','slit',.6),O(7.02,7.22,4.0,5.1,'flat','slit',.6),O(11.72,11.9,4.0,5.0,'flat','slit',.6),O(16.47,17.07,3.92,4.95,'flat','window',.6),O(21.0,21.65,4.0,5.02,'flat','blind',.22)],
 sudN=[O(2.18,4.08,-1.97,.38,'round','glazed',.95),O(6.22,7.1,-1.97,.08,'round','glazed',.95,one=1),O(.17,.9,-1.05,.42,'round','lancet',.7),O(.02,1.0,1.15,2.76,'round','window',.6)],
 sudO=[O(2.73,3.3,2.03,3.92,'flat','window',.5,bars=(1,2)),O(7.33,8.92,-1.04,1.8,'round','blind',1.05)],
 sudS=[O(1.72,2.58,-2.2,-.45,'flat','glazed',.8,one=1),O(3.5,4.72,-2.2,-.32,'seg','glazed',.8),O(2.18,2.56,1.52,2.86,'flat','window',.5,bars=(1,1)),O(2.56,2.86,3.52,4.22,'flat','window',.5,bars=(1,1)),
  O(5.12,5.72,3.38,4.0,'flat','window',.4,bars=(1,1)),O(5.88,6.46,3.38,4.0,'flat','window',.4,bars=(1,1)),O(5.12,5.72,2.3,3.2,'flat','window',.4,bars=(1,1)),O(5.88,6.46,2.3,3.2,'flat','window',.4,bars=(1,1))],
 sudC=[O(.95,1.18,2.28,2.75,'flat','slit',.4)],
 pignon=[O(3.22,4.52,-2.25,.42,'flat','glazed',.7),O(3.3,3.96,3.95,5.32,'flat','window',.5,bars=(1,2)),O(4.1,4.74,3.95,5.32,'flat','window',.5,bars=(1,2)),O(3.3,3.94,5.6,6.36,'seg','window',.5,bars=(1,1)),O(4.1,4.72,5.6,6.36,'seg','window',.5,bars=(1,1)),O(1.63,1.98,.02,.92,'flat','window',.4,bars=(1,1)),O(5.75,6.05,.1,.98,'flat','window',.4,bars=(1,1))],
 soN=[O(2.6,4.55,-1.95,.52,'round','porch',1.3,ring=.42),O(4.3,5.35,1.36,2.95,'flat','door',.85),O(2.61,3.23,2.42,3.41,'flat','window',.3,bars=(1,2)),O(2.75,3.24,3.95,4.7,'flat','blind',.25,wood=1)],
 soE=[], soS=[O(1.0,1.6,.1,3.28,'point','lancet',.14),O(3.4,3.95,.08,3.2,'round','lancet',.14),O(5.75,6.3,.1,3.22,'round','lancet',.14)],
 soO=[O(2.05,2.99,1.05,2.95,'flat','blind',.22,wood=1)],
 galS=[O(.6,2.68,-2.0,.45,'round','porch',.75,ring=.33)],galO3=[O(2.55,2.91,2.3,3.35,'flat','window',.4,bars=(1,2)),O(3.11,3.47,2.3,3.35,'flat','window',.4,bars=(1,2))],
 galI=[], galH=[O(.02,.62,1.36,3.42,'flat','door',.15),*[O(a,b,1.36,3.46,'flat','door',.15) for a,b in((5.15,5.9),(6.6,7.3),(11.7,12.45),(13.1,13.85),(18.07,18.82),(19.57,20.3))],*[O(a,a+.28,2.72,3.3,'flat','window',.15,bars=(1,1)) for a in(1.32,4.22,8.02,10.72,14.5,17.18,21.05)]],
 galO1=[O(1.8,2.95,-1.75,.03,'flat','door',.6),O(6.77,8.12,-1.9,.78,'seg','door',1.0),O(8.05,9.08,1.02,3.12,'flat','window',.6,bars=(2,3)),O(8.05,8.98,3.42,4.5,'flat','window',.6,bars=(2,2)),O(10.3,11.2,1.25,3.42,'seg','blind',.3,wood=1),O(10.45,11.4,3.75,4.5,'flat','window',.6,bars=(2,1)),
  *[O(a,b,2.38+(a<2)*.02,3.4+(a<2)*.3,'flat','window',.5,bars=(1,2)) for a,b in((.35,.78),(.93,1.37),(13.72,14.14),(14.32,14.74),(20.22,20.64),(20.78,21.2))],O(5.93,6.3,2.88,3.62,'flat','window',.5,bars=(1,1))],
 noS=[O(1.95,3.0,-1.57,.78,'seg','door',.7),O(4.8,5.63,-.67,.72,'seg','window',.4,bars=(2,4)),O(2.4,3.04,1.5,3.48,'flat','door',.5),O(4.62,5.27,2.17,3.12,'flat','window',.4,bars=(2,3))],
 noE=[O(5.84,6.56,2.12,3.14,'flat','window',.4,bars=(2,3)),O(5.84,6.56,-.62,.43,'flat','window',.4,bars=(2,3))],
 reS=[O(2.17,3.15,-1.82,-.02,'flat','door',.6)],
 porS=[],porS2=[],porN=[],porN2=[],
 estE=[O(1.4,2.08,3.36,4.7,'flat','window',.6,bars=(2,3)),O(1.55,2.2,-.45,.7,'flat','window',.6,bars=(2,3)),O(6.45,7.12,3.36,4.7,'flat','window',.6,bars=(2,3)),O(6.53,7.3,-.45,.75,'flat','window',.6,bars=(2,3)),O(10.18,11.85,-1.92,.77,'round','door',1.38),O(11.32,11.9,4.1,5.02,'flat','blind',.2),
  O(14.97,15.6,-.97,1.4,'round','lancet',.2),O(17.72,18.72,-.75,1.62,'round','lancet',.2),O(21.08,21.72,-1.07,1.47,'round','lancet',.2),O(16.58,16.74,4.12,5.2,'flat','slit',.6),O(21.42,21.56,4.12,5.25,'flat','slit',.6),O(26.05,26.32,4.2,5.25,'flat','slit',.6),O(24.4,28.0,-1.35,1.6,'round','open',.9,h=1.35)])
