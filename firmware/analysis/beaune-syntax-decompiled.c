/* ===== TARGET 0x8012910c =====
Function: FUN_8012910c @ 8012910c
Direct callers:
*/

/* WARNING: Removing unreachable block (ram,0x801291bc) */
/* WARNING: Removing unreachable block (ram,0x801291c8) */
/* WARNING: Removing unreachable block (ram,0x801291cc) */
/* WARNING: Removing unreachable block (ram,0x801291ec) */
/* WARNING: Removing unreachable block (ram,0x801291f8) */
/* WARNING: Removing unreachable block (ram,0x801291fc) */
/* WARNING: Removing unreachable block (ram,0x8012921c) */

void FUN_8012910c(int param_1)

{
  uint uVar1;
  int iVar2;
  
  if (*(int *)(param_1 + 0x34) < 2) {
    *(int *)(param_1 + 0x34) = *(int *)(param_1 + 0x34) + 1;
    if (*(int *)(param_1 + 0x30) < 2) {
      iVar2 = *(int *)(param_1 + 0x30) + 1;
      *(int *)(param_1 + 0x30) = iVar2;
      if (iVar2 != 1) {
        uVar1 = *(int *)(param_1 + 0x28) + 4;
        if (param_1 + 0x24U < uVar1) {
          uVar1 = param_1 + 0x20;
        }
        *(uint *)(param_1 + 0x28) = uVar1;
      }
                    /* WARNING: Subroutine does not return */
      FUN_8000e784(4,*(undefined4 *)(param_1 + 0x28));
    }
  }
                    /* WARNING: Subroutine does not return */
  FUN_80008120(0,0,0,0x28,s_____________Spu_control_Video_En_801e2ea8 + 0x1c,0x2b7);
}


/* ===== TARGET 0x801280b8 =====
Function: FUN_801280b8 @ 801280b8
Direct callers:
  FUN_80128708 @ 80128708
*/

void FUN_801280b8(int param_1,undefined4 param_2,int param_3)

{
  int *piVar1;
  int iVar2;
  int in_t0;
  int in_t1;
  int unaff_s0;
  int *unaff_s1;
  int unaff_s2;
  int *unaff_s3;
  int *unaff_s4;
  int unaff_s5;
  int unaff_s6;
  int unaff_s7;
  int unaff_s8;
  int in_stack_00000020;
  
  while( true ) {
    iVar2 = (param_1 - param_3) + in_t1;
    *unaff_s3 = iVar2;
    if ((in_t0 == 0) && (unaff_s1[1] < iVar2)) {
      *unaff_s3 = unaff_s1[1];
    }
    if (unaff_s2 <= unaff_s0) break;
    if (unaff_s0 < *(int *)(unaff_s6 + 0x10)) {
      iVar2 = *(int *)(unaff_s6 + 0xc);
    }
    else {
      if (unaff_s5 != 0) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(unaff_s8 + 0x735c,unaff_s7 + 0x2efc,0x9e);
      }
      iVar2 = *(int *)(unaff_s6 + 0xc);
    }
    param_1 = *unaff_s3;
    piVar1 = (int *)(iVar2 + unaff_s0 * 4);
    if (unaff_s4 < piVar1) {
      piVar1 = piVar1 + -2;
    }
    param_3 = *piVar1;
    unaff_s0 = unaff_s0 + 1;
  }
  iVar2 = *unaff_s1;
  unaff_s1[7] = param_1 - param_3;
  unaff_s1[6] = in_stack_00000020;
  if (iVar2 == 0) {
                    /* WARNING: Subroutine does not return */
    FUN_80008120(0,0,0,0x3f);
  }
                    /* WARNING: Subroutine does not return */
  FUN_8000f5b0((int)((ulonglong)((longlong)unaff_s1[6] * 90000) >> 0x20),
               (int)((longlong)unaff_s1[6] * 90000),iVar2 >> 0x1f,iVar2);
}


/* ===== TARGET 0x80127cf0 =====
Function: FUN_80127cf0 @ 80127cf0
Direct callers:
  FUN_801288a8 @ 801288a8
*/

/* WARNING: Control flow encountered bad instruction data */

void FUN_80127cf0(void)

{
  int unaff_s2;
  int unaff_s3;
  char *pcStack00000010;
  undefined4 uStack00000014;
  undefined4 in_stack_00000058;
  
  *(undefined4 *)(unaff_s2 + 4) = in_stack_00000058;
  if (unaff_s3 == 0) {
    pcStack00000010 = s_____________Spu_control_Video_En_801e2ea8 + 0x1c;
                    /* WARNING: Subroutine does not return */
    uStack00000014 = 0x36;
    FUN_80008120();
  }
                    /* WARNING: Bad instruction - Truncating control flow here */
  halt_baddata();
}


/* ===== TARGET 0x8013583c =====
Function: FUN_8013583c @ 8013583c
Direct callers:
  FUN_80135820 @ 80135820
  FUN_80135da0 @ 80135da0
*/

/* WARNING: Control flow encountered bad instruction data */

void FUN_8013583c(int *param_1)

{
  int in_v0;
  char *pcStack00000010;
  undefined4 uStack00000014;
  int in_stack_00000040;
  int in_stack_00000048;
  
  *param_1 = in_v0 + 1;
  param_1[1] = in_stack_00000048;
  if (in_stack_00000040 == 0) {
    pcStack00000010 = s_____________Spu_control_Video_En_801eb8d8 + 0x34;
                    /* WARNING: Subroutine does not return */
    uStack00000014 = 0x36;
    FUN_80008120(0,0,0,0x3f);
  }
                    /* WARNING: Bad instruction - Truncating control flow here */
  halt_baddata();
}


/* ===== TARGET 0x80135a1c =====
Function: FUN_80135a1c @ 80135a1c
Direct callers:
*/

/* WARNING: Removing unreachable block (ram,0x80135ae4) */
/* WARNING: Removing unreachable block (ram,0x80135b88) */

void FUN_80135a1c(int *param_1,int param_2,int *param_3,int param_4)

{
  int iVar1;
  int *piVar2;
  int iVar3;
  int iVar4;
  int iVar5;
  int local_40;
  
  iVar4 = param_1[4];
  iVar3 = param_1[2];
  param_4 = param_1[8] - param_4;
  param_1[8] = param_4 + iVar4;
  if ((iVar3 == 0) && (param_1[1] < param_4 + iVar4)) {
    param_1[8] = param_1[1];
  }
  local_40 = param_1[8];
  iVar5 = 1;
  if (1 < *(int *)(param_2 + 0x18)) {
    iVar1 = *(int *)(param_2 + 0x14);
    while( true ) {
      if (iVar1 <= iVar5) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(&DAT_802074b8,s_get_mpf_1___VP___ptr_____E_OK_801eb92c + 0x1c,0x9e);
      }
      piVar2 = (int *)(*(int *)(param_2 + 0x10) + iVar5 * 4);
      if ((int *)(param_2 + 8) < piVar2) {
        piVar2 = piVar2 + -3;
      }
      iVar5 = iVar5 + 1;
      param_4 = local_40 - *piVar2;
      local_40 = param_4 + iVar4;
      if ((iVar3 == 0) && (param_1[1] < local_40)) {
        local_40 = param_1[1];
      }
      if (*(int *)(param_2 + 0x18) <= iVar5) break;
      iVar1 = *(int *)(param_2 + 0x14);
    }
  }
  iVar5 = 0;
  if (0 < param_3[4]) {
    iVar1 = param_3[3];
    while( true ) {
      if (iVar1 <= iVar5) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(&DAT_802074b8,s_get_mpf_1___VP___ptr_____E_OK_801eb92c + 0x1c,0x9e);
      }
      piVar2 = (int *)(param_3[2] + iVar5 * 4);
      if (param_3 < piVar2) {
        piVar2 = piVar2 + -1;
      }
      iVar5 = iVar5 + 1;
      param_4 = local_40 - *piVar2;
      local_40 = param_4 + iVar4;
      if ((iVar3 == 0) && (param_1[1] < local_40)) {
        local_40 = param_1[1];
      }
      if (param_3[4] <= iVar5) break;
      iVar1 = param_3[3];
    }
  }
  param_1[7] = param_4;
  param_1[6] = local_40;
  if (*param_1 == 0) {
                    /* WARNING: Subroutine does not return */
    FUN_80008120(0,0,0,0x3f,s_____________Spu_control_Video_En_801eb8d8 + 0x34,0x9c);
  }
                    /* WARNING: Subroutine does not return */
  FUN_801000dc(param_1[6],90000,*param_1);
}


/* ===== TARGET 0x8013c5c4 =====
Function: FUN_8013c5c4 @ 8013c5c4
Direct callers:
*/

void FUN_8013c5c4(int *param_1,int param_2,int param_3)

{
  int unaff_gp;
  
  *param_1 = unaff_gp + -0x55b8;
  param_1[4] = 8;
  param_1[1] = param_2;
  param_1[2] = param_3;
  param_1[3] = 0;
  if ((param_2 == 0) || (param_3 == 0)) {
                    /* WARNING: Subroutine does not return */
    FUN_8000343c(s_____________Spu_control_Video_En_801ecdf8 + 0x18,
                 s__size_t_____fdt_addr________0x40_801ece34,0x27);
  }
  param_1[6] = 0;
  *(undefined1 *)(param_1 + 5) = 0;
  *param_1 = unaff_gp + -0x5598;
  return;
}


