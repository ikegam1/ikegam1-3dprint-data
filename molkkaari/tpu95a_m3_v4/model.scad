$fn=80;
part=1;
// original ruler coordinates: X length, Y vertical in use, Z depth
module shell(a,b){difference(){translate([a,-16,-13.5])cube([b-a,32,18]);translate([a+2.4,-16.1,-11.1])cube([b-a-4.8,29.7,13.2]);}}
module pegbase(x,dir=1,c=0){translate([x,0,-4.5])scale([dir,1,1])translate([-.2,-9-c,-5-c])cube([12.2+c,18+2*c,10+2*c]);}
module barb(x,dir=1,c=0){translate([x,0,-4.5])scale([dir,1,1]) for(z=[-1,1]) scale([1,1,z]) translate([0,0,4.8]) rotate([90,0,0]) linear_extrude(8+2*c,center=true) polygon([[6-c,0],[6-c,1.0+c],[9+c,1.0+c],[11+c,0]]);}
module peg(x,dir=1,c=0){union(){pegbase(x,dir,c);barb(x,dir,c);}}
module socket(x,dir=1){peg(x,dir,.35);}
module collar(x,dir){translate([x,0,0])scale([dir,1,1])translate([0,-12,-12])cube([14,24,15]);}
module original(left){intersection(){if(left)translate([-187.5,0,0])import("RULER_01.stl");else import("RULER_02.stl");translate([left?-28:-6,-11,-10])cube([34,22,25]);}}
module sector(a,b){translate([0,11,8])rotate([90,0,0])linear_extrude(5)polygon(concat([for(t=[a:1:b])[18*cos(t),18*sin(t)]],[for(t=[b:-1:a])[10*cos(t),10*sin(t)]]));}
// sector is on Y=6..11; move outward to avoid original fork
module stop(left){translate([0,5,0])if(left)sector(-150,-45);else sector(-90,-35);}
module hinge(left){difference(){union(){original(left);if(left){shell(-132.8,-12.8);translate([-28,-10,-.2])cube([15.3,20,4.7]);}else{shell(12.8,132.8);translate([12.7,-10,-.2])cube([15.3,20,4.7]);}stop(left);mirror([0,1,0])stop(left);if(left)collar(-132.8,1);else collar(132.8,-1);}if(left)socket(-132.8,1);else socket(132.8,-1);}}
module tail(left,central=false,male=false){difference(){union(){if(left){shell(-252.8,-132.8);peg(-132.8,1);}else{shell(132.8,252.8);peg(132.8,-1);}if(central&&!male)collar(left?-252.8:252.8,left?1:-1);if(central&&male){translate([-263,-16,-13.5])cube([10.4,32,18]);peg(-263,-1);}}if(central&&male)translate([-257.8,0,-4.5])rotate([-90,0,0])cylinder(d=5,h=40,center=true);if(central&&!male)socket(left?-252.8:252.8,left?1:-1);}}
module p(i){if(i==1)tail(true);if(i==2)hinge(true);if(i==3)hinge(false);if(i==4)mirror([1,0,0])tail(true,true,true);if(i==5)tail(true,true,false);if(i==6)mirror([1,0,0])hinge(false);if(i==7)mirror([1,0,0])hinge(true);if(i==8)mirror([1,0,0])tail(true);}
// orient to use original ruler print orientation
p(part);
