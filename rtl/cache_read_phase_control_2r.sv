module cache_read_phase_control_2r (
    input  logic r0_req,
    input  logic r0_wordline_window,
    input  logic r0_sense_window,
    output logic r0_precharge_n,
    output logic r0_decode_en,
    output logic r0_sense_en,
    input  logic r1_req,
    input  logic r1_wordline_window,
    input  logic r1_sense_window,
    output logic r1_precharge_n,
    output logic r1_decode_en,
    output logic r1_sense_en
);
    // Combinational phase shell: the physical macro will replace the window
    // inputs with tracking-replica-generated phases characterized after PEX.
    always_comb begin
        r0_precharge_n = r0_req;
        r0_decode_en   = r0_req & r0_wordline_window & ~r0_sense_window;
        r0_sense_en    = r0_req & r0_sense_window;
        r1_precharge_n = r1_req;
        r1_decode_en   = r1_req & r1_wordline_window & ~r1_sense_window;
        r1_sense_en    = r1_req & r1_sense_window;
    end
endmodule

