/* ===== TARGET 0x8013fcf4 =====
Function: FUN_8013fcf4 @ 8013fcf4
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

void FUN_8013fcf4(void)

{
  int unaff_s6;
  int unaff_s7;
  
                    /* WARNING: Subroutine does not return */
  FUN_8000343c(unaff_s7 + -0x2fdc,unaff_s6 + -0x2f8c,0x49);
}


/* ===== TARGET 0x8013faf0 =====
Function: FUN_8013faf0 @ 8013faf0
Direct callers:
*/

uint FUN_8013faf0(int *param_1,uint *param_2,int *param_3,int param_4)

{
  int iVar1;
  uint uVar2;
  int *piVar3;
  uint uVar4;
  uint uVar5;
  int *piVar6;
  int *piVar7;
  uint *puVar8;
  uint *puVar9;
  undefined4 *in_t0;
  uint *puVar10;
  undefined4 *puVar11;
  undefined1 in_t1;
  int in_t2;
  uint uVar12;
  int iVar13;
  int unaff_s8;
  int iStack_8;
  
  if (*param_3 == 0) {
                    /* WARNING: Subroutine does not return */
    FUN_8000343c(s_tal___802075bc,s__NumOfUnusedBits_>__bit_size_____801ed060 + 0x4c,0x5e);
  }
  iVar13 = *(int *)(*param_3 + 4) + -0x80000000;
  uVar12 = 0;
  piVar7 = param_3 + 0x14;
  do {
    iVar1 = FUN_80149eb8(piVar7,uVar12);
    if (iVar1 != 0) {
      iVar13 = FUN_8014a710(piVar7);
      if ((iVar13 != 0) || (iVar13 = FUN_8014ad50(piVar7), iVar13 != 0)) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(s_____________Spu_control_Video_En_801ecff8 + 0x2c,
                     s__NumOfUnusedBits_>__bit_size_____801ed060 + 0x14,0x49);
      }
      FUN_80141fb8(param_1,uVar12,piVar7);
      uVar12 = FUN_8013fa68();
      return uVar12;
    }
    uVar12 = uVar12 + 1;
  } while (uVar12 < 4);
  iVar1 = FUN_8014a710(piVar7);
  if (iVar1 != 0) {
    FUN_80141ce8();
    piVar3 = (int *)0x0;
    piVar6 = piVar7;
    puVar11 = in_t0;
    piVar7 = param_1;
    goto LAB_8013fa90;
  }
  iVar1 = FUN_8014ad50(piVar7);
  if (iVar1 == 0) {
    uVar2 = (uint)*(byte *)(param_3 + 0x12);
    piVar3 = param_3 + 0x12;
    uVar12 = 0;
    if (uVar2 == 0) {
LAB_8013fbcc:
      puVar8 = (uint *)*param_1;
      puVar10 = puVar8 + 0x3c0;
      puVar9 = param_2;
      do {
        uVar2 = puVar8[1];
        uVar4 = puVar8[2];
        uVar5 = puVar8[3];
        *puVar9 = *puVar8;
        puVar8 = puVar8 + 4;
        puVar9[1] = uVar2;
        puVar9[2] = uVar4;
        puVar9[3] = uVar5;
        puVar9 = puVar9 + 4;
      } while (puVar8 != puVar10);
      FUN_8013fcf4(param_1,param_2,iVar13);
      uVar2 = FUN_8013fcbc(param_1,iVar13);
      *param_2 = *param_2 | uVar2;
      return uVar12;
    }
    if ((*(byte *)(param_3 + 0x12) & 1) != 0) {
      FUN_8013ff9c(param_1,piVar3,iVar13);
      goto LAB_8013fab4;
    }
    if (-1 < (int)(uVar2 << 0x1c)) {
      uVar12 = uVar2;
      if (-1 < (int)(uVar2 << 0x1e)) goto LAB_8013fbcc;
      FUN_8013ffb8(param_1,piVar3,iVar13);
      goto LAB_8013fad0;
    }
    FUN_80149044(piVar7);
    FUN_80149644(piVar7);
    unaff_s8 = FUN_80140054(param_1,piVar3,iVar13);
  }
  else {
    piVar6 = piVar7;
    puVar11 = in_t0;
    uVar12 = FUN_80141e50();
    in_t0 = (undefined4 *)(uint)*(byte *)(param_3 + 0x12);
    while( true ) {
      *in_t0 = 0;
      in_t0 = in_t0 + 1;
      piVar3 = param_1;
      if (uVar12 == 0) break;
LAB_8013fa90:
      param_1 = (int *)((int)piVar3 + 1);
      uVar12 = (uint)(param_1 < (int *)0x3c0);
    }
    piVar7[0xb43] = (int)piVar6;
    in_t0 = puVar11;
LAB_8013fab4:
    piVar7[0xb45] = in_t2;
    *(undefined1 *)(piVar7 + 0xb4a) = in_t1;
  }
  piVar7[0xb46] = unaff_s8;
  *piVar7 = (int)in_t0;
  piVar7[0xb47] = iStack_8;
LAB_8013fad0:
  piVar7[0xb44] = param_4;
  FUN_80142370();
  uVar12 = FUN_80142620(piVar7);
  return uVar12;
}


