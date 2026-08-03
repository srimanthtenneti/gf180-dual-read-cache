module cache_local_row_decoder_2r (
    input  logic        r0_tile_en,
    input  logic [5:0]  r0_row_addr,
    output logic [63:0] r0_rwl,
    input  logic        r1_tile_en,
    input  logic [5:0]  r1_row_addr,
    output logic [63:0] r1_rwl
);
    cache_local_row_decoder u_r0 (
        .tile_en(r0_tile_en), .row_addr(r0_row_addr), .row_onehot(r0_rwl)
    );
    cache_local_row_decoder u_r1 (
        .tile_en(r1_tile_en), .row_addr(r1_row_addr), .row_onehot(r1_rwl)
    );
endmodule

