// VietQPU Stage 1 — Light-Tight Optical & Microwave Enclosure (CW-ODMR v0.1)
// All units in millimeters. Print in matte black SLA/PETG or CNC black-anodized 6061 aluminum.
// SAFETY: Includes labyrinth light trap and lid interlock switch pocket for Class 3B 520nm laser.

$fn = 64;

box_l = 120;
box_w = 90;
box_h = 55;
wall  = 4;
rim_h = 4;

module main_enclosure_body() {
    difference() {
        // Outer shell
        cube([box_l, box_w, box_h]);
        // Inner optical cavity
        translate([wall, wall, wall])
            cube([box_l - 2*wall, box_w - 2*wall, box_h]);
        // Labyrinth step on top rim for light-tight lid seal
        translate([wall/2, wall/2, box_h - rim_h])
            cube([box_l - wall, box_w - wall, rim_h + 1]);
        // Left SMA RF IN bulkhead hole (center y=45, z=22)
        translate([-1, 45, 22]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        // Right SMA 50-Ohm Load bulkhead hole
        translate([box_l - wall - 1, 45, 22]) rotate([0, 90, 0]) cylinder(d=6.5, h=wall+2);
        // Rear USB / Power / TIA Shielded Cable Grommet
        translate([25, box_w - wall - 1, 18]) rotate([-90, 0, 0]) cylinder(d=10.0, h=wall+2);
        // Front M6 Threaded Rail Hole for 1-axis NdFeB Zeeman Magnet Translation
        translate([60, -1, 22]) rotate([-90, 0, 0]) cylinder(d=6.2, h=wall+2);
    }

    // Internal 520 nm Laser Module Cradle (12 mm standard brass barrel)
    translate([18, 45, wall]) difference() {
        translate([-8, -10, 0]) cube([16, 20, 26]);
        translate([-9, 0, 18]) rotate([0, 90, 0]) cylinder(d=12.3, h=18);
    }

    // Internal Center Stage Pedestal for Omega PCB Antenna (40x30 mm, diamond at z=22 mm)
    translate([40, 30, wall]) difference() {
        cube([40, 30, 14]);
        translate([4, 4, 0]) cube([32, 22, 15]); // Clearance underneath antenna
    }

    // Internal 25 mm Long-Pass Optical Filter (RG645) Slot + BPW34 TIA Bay
    translate([86, 30, wall]) difference() {
        cube([8, 30, 32]);
        translate([2, 2.5, 5]) cube([4, 25.4, 28]); // 25 mm filter slot
    }

    // Lid Safety Interlock Microswitch Pocket (cuts 520 nm laser if lid opens)
    translate([wall, wall, box_h - 18]) difference() {
        cube([16, 10, 12]);
        translate([2, 2, 2]) cube([12, 6, 11]);
    }
}

module light_tight_lid() {
    translate([0, box_w + 15, 0]) {
        union() {
            cube([box_l, box_w, 4]);
            // Mating light-trap lip
            translate([wall/2 + 0.3, wall/2 + 0.3, 4])
                difference() {
                    cube([box_l - wall - 0.6, box_w - wall - 0.6, rim_h]);
                    translate([wall/2, wall/2, -1])
                        cube([box_l - 2*wall - 0.6, box_w - 2*wall - 0.6, rim_h + 2]);
                }
        }
    }
}

main_enclosure_body();
light_tight_lid();
