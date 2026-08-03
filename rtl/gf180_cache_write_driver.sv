// Differential tri-state write driver.  Disabled outputs are high impedance,
// allowing the read/precharge circuitry to own BL/BR.
module gf180_cache_write_driver (
    input  logic data_in,
    input  logic write_en,
    output wire  bl,
    output wire  br
);
    wire data_n;
    gf180mcu_fd_sc_mcu9t5v0__inv_4 u_data_inv (.I(data_in), .ZN(data_n));
    gf180mcu_fd_sc_mcu9t5v0__bufz_16 u_bl (
        .EN(write_en), .I(data_in), .Z(bl)
    );
    gf180mcu_fd_sc_mcu9t5v0__bufz_16 u_br (
        .EN(write_en), .I(data_n), .Z(br)
    );
endmodule

