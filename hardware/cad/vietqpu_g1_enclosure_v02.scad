// VietQPU Stage 1 v0.2 — 90-Degree Orthogonal Optical & Microwave Enclosure (Zero-Autofluorescence)
// Units: mm. Fabricate in matte-black SLA/PETG (prototype) or black-anodized 6061 Aluminum (final).
//
// OPTICAL GEOMETRY (FIXES v0.1 STRAIGHT-THROUGH SATURATION):
//   +X Axis : 520 nm Laser -> Diamond at (65, 55, 25) -> Conical Black Beam Dump at x=122
//   +Y Axis : 90-deg Red Fluorescence -> Aspheric Lens -> Dielectric LP650 (OD6) -> Detector Bay
//   -Y Axis : External M6 Lead Screw for 1-axis NdFeB Zeeman Magnet (adjust with lid CLOSED!)

$fn = 64;

box_l = 130;
box_w = 110;
box_h = 60;
wall  = 4;
rim_h = 4;

module v02_enclosure_body() {
    difference() {
        cube([box_l, box_w, box_h]);
        // Inner optical cavity
        translate([wall, wall, wall])
            cube([box_l - 2*wall, box_w - 2*wall, box_h]);
        // Light-trap labyrinth rim step
        translate([wall/2, wall/2, box_h - rim_h])
            cube([box_l - wall, box_w - wall, rim_h + 1]);

        // RF SMA Bulkhead Holes along Y=55 (front/back feed to 40x30 mm Omega PCB rotated or inline)
        // Left SMA RF IN & Right SMA 50-Ohm Load on -Y/+Y or +X/-X:
        // Here Laser enters at Left wall (x=0, y=55, z=28), SMA coaxial feed enters along z=18
        translate([-1, 35, 18]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2); // SMA RF IN
        translate([box_l - wall - 1, 35, 18]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2); // SMA LOAD

        // External M6 Threaded Zeeman Magnet Rail on -Y front wall (x=65, y=0, z=28)
        translate([65, -1, 28]) rotate([-90, 0, 0]) cylinder(d=6.2, h=wall+2);

        // Shielded USB / TIA Power Cable Grommet on +Y rear wall
        translate([105, box_w - wall - 1, 22]) rotate([-90, 0, 0]) cylinder(d=10.0, h=wall+2);
    }

    // 1. 520 nm Laser Barrel Cradle along +X (x=18, y=55, z=28)
    translate([18, 55, wall]) difference() {
        translate([-8, -10, 0]) cube([16, 20, 32]);
        translate([-9, 0, 24]) rotate([0, 90, 0]) cylinder(d=12.3, h=18);
    }

    // 2. Conical Matte-Black Beam Dump on +X wall (absorbs 50 mW green beam -> zero scatter!)
    translate([box_l - wall - 16, 55, wall]) difference() {
        translate([0, -12, 0]) cube([16, 24, 34]);
        translate([-1, 0, 24]) rotate([0, 90, 0]) cylinder(d1=14.0, d2=2.0, h=15);
    }

    // 3. Center Diamond + 4-Layer Omega PCB Pedestal (center at x=65, y=55, z=28)
    translate([45, 40, wall]) difference() {
        cube([40, 30, 16]);
        translate([4, 4, 0]) cube([32, 22, 17]);
    }

    // 4. 90-Degree (+Y) Aspheric Condenser Lens Holder (f=12 mm, at x=65, y=76, z=28)
    translate([65, 76, wall]) difference() {
        translate([-15, -3, 0]) cube([30, 6, 34]);
        translate([0, -4, 24]) rotate([-90, 0, 0]) cylinder(d=13.0, h=8);
    }

    // 5. 90-Degree (+Y) Dielectric Long-Pass Filter Slot (25.4 mm LP650 OD6, at x=65, y=84)
    translate([65, 84, wall]) difference() {
        translate([-16, -3, 0]) cube([32, 6, 36]);
        translate([-12.9, -1.6, 8]) cube([25.8, 3.2, 28]);
    }

    // 6. Hot-Swappable Detector Bay (+Y, y=90..104): accepts PhotoTIA v0.2 OR Plan-B commercial module
    translate([45, 90, wall]) difference() {
        cube([40, 14, 10]);
        translate([3, 3, 2]) cube([34, 8, 9]);
    }

    // 7. Lid Safety Interlock Microswitch Pocket (cuts 520 nm laser instantly if lid opens)
    translate([wall, wall, box_h - 18]) difference() {
        cube([16, 10, 12]);
        translate([2, 2, 2]) cube([12, 6, 11]);
    }
}

module v02_light_tight_lid() {
    translate([0, box_w + 15, 0]) {
        union() {
            cube([box_l, box_w, 4]);
            translate([wall/2 + 0.3, wall/2 + 0.3, 4])
                difference() {
                    cube([box_l - wall - 0.6, box_w - wall - 0.6, rim_h]);
                    translate([wall/2, wall/2, -1])
                        cube([box_l - 2*wall - 0.6, box_w - 2*wall - 0.6, rim_h + 2]);
                }
        }
    }
}

v02_enclosure_body();
v02_light_tight_lid();
