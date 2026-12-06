// TradeLab: exportação histórica de um pregão WIN, em horário de servidor XP/Brasília.
#property version "1.00"
#property script_show_inputs
input string Contrato="WINM26";
input datetime Pregao=D'2026.06.10';

void OnStart()
{
   string dia=TimeToString(Pregao,TIME_DATE);
   datetime inicio=StringToTime(dia);
   if(inicio<=0 || (inicio>=D'2026.07.01' && inicio<=D'2026.11.10'))
   {
      Print("Data inválida ou dentro da reserva: ",dia);
      return;
   }
   if(StringLen(Contrato)!=6 || StringSubstr(Contrato,0,3)!="WIN" ||
      StringFind("GJMQVZ",StringSubstr(Contrato,3,1))<0 ||
      StringFind("0123456789",StringSubstr(Contrato,4,1))<0 ||
      StringFind("0123456789",StringSubstr(Contrato,5,1))<0)
   {
      Print("Informe o vencimento, por exemplo WINM26.");
      return;
   }
   if(!SymbolSelect(Contrato,true))
   {
      Print("Contrato indisponível neste terminal: ",Contrato," erro ",GetLastError());
      return;
   }
   string destino="TradeLab\\"+Contrato+"_"+dia+"_ticks.tsv";
   string temp=destino+"."+IntegerToString(ChartID())+".tmp";
   int f=FileOpen(temp,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t');
   if(f==INVALID_HANDLE) { Print("Erro ao criar arquivo: ",GetLastError()); return; }
   bool ok=FileWrite(f,"<DATE>","<TIME>","<BID>","<ASK>","<LAST>","<VOLUME>","<FLAGS>")>0;
   long anterior=-1, total=0;
   ulong base=(ulong)inicio*1000;
   for(int h=0; h<24 && ok && !IsStopped(); h++)
   {
      ulong de=base+h*3600000, ate=de+3599999;
      MqlTick ticks[];
      ResetLastError();
      int n=CopyTicksRange(Contrato,ticks,COPY_TICKS_TRADE,de,ate);
      int erro=GetLastError();
      if(n<0 || erro!=0) { Print("Falha na consulta, hora ",h,", erro ",erro); ok=false; break; }
      for(int i=0;i<n;i++)
      {
         MqlTick t=ticks[i];
         if((t.flags&TICK_FLAG_LAST)==0) continue;
         double volume=t.volume_real>0?t.volume_real:(double)t.volume;
         if(t.last<=0 || volume<=0 || t.time_msc<anterior ||
            (ulong)t.time_msc<de || (ulong)t.time_msc>ate) { ok=false; break; }
         anterior=t.time_msc;
         string hora=TimeToString((datetime)(anterior/1000),TIME_SECONDS)+StringFormat(".%03d",(int)(anterior%1000));
         if(FileWrite(f,dia,hora,"","",DoubleToString(t.last,0),DoubleToString(volume,8),t.flags)==0)
         { ok=false; break; }
         total++;
      }
   }
   FileClose(f);
   if(ok && !IsStopped() && total>0 && FileMove(temp,0,destino,FILE_REWRITE))
      Print("Exportados ",total," negócios: MQL5\\Files\\",destino);
   else
   {
      FileDelete(temp);
      Print("Exportação não publicada: ",Contrato," ",dia,", registros lidos ",total);
   }
}
