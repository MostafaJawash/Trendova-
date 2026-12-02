package main

import (
 "context"
 "log/slog"
 "net"
 "os"
 "os/signal"
 "syscall"
 "time"
 inventoryv1 "inventory-service/gen/inventoryv1"
 "inventory-service/internal/config"
 obs "inventory-service/internal/observability"
 "inventory-service/internal/server"
 "inventory-service/internal/store"
 "github.com/jackc/pgx/v5/pgxpool"
 "google.golang.org/grpc"
 "google.golang.org/grpc/health"
 healthpb "google.golang.org/grpc/health/grpc_health_v1"
 "google.golang.org/grpc/metadata"
 "google.golang.org/grpc/reflection"
 "google.golang.org/grpc/status"
)

var instance,_=os.Hostname()
func fields(ctx context.Context,event,message string,extra ...any) []any { base:=[]any{"service","inventory","instance",instance,"event",event,"message",message,"correlation_id",obs.CorrelationID(ctx)};return append(base,extra...) }
func logger(ctx context.Context,req any,info *grpc.UnaryServerInfo,h grpc.UnaryHandler)(any,error){cid:="";if md,ok:=metadata.FromIncomingContext(ctx);ok {if values:=md.Get("x-correlation-id");len(values)>0{cid=values[0]}};ctx=obs.WithCorrelationID(ctx,cid);start:=time.Now();r,e:=h(ctx,req);slog.InfoContext(ctx,"grpc_request",fields(ctx,"grpc_request","Inventory RPC completed","rpc",info.FullMethod,"duration_ms",float64(time.Since(start).Microseconds())/1000,"status",status.Code(e).String())...);return r,e}
func recoverer(ctx context.Context,req any,info *grpc.UnaryServerInfo,h grpc.UnaryHandler)(r any,e error){defer func(){if x:=recover();x!=nil{slog.ErrorContext(ctx,"panic",fields(ctx,"panic","Recovered panic","error",x)...);e=status.Error(13,"internal error")}}();return h(ctx,req)}
func main(){slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout,&slog.HandlerOptions{ReplaceAttr:func(_ []string,a slog.Attr)slog.Attr{if a.Key==slog.TimeKey{a.Key="ts"};return a}})));c:=config.Load();ctx,cancel:=context.WithTimeout(context.Background(),30*time.Second);defer cancel();var db *pgxpool.Pool;for {p,e:=store.Connect(ctx,c.DatabaseURL);if e==nil{db=p;break};if ctx.Err()!=nil{slog.Error("startup_failed",fields(ctx,"startup_failed","Database connection failed","error",e)...);os.Exit(1)};slog.Warn("database_wait",fields(ctx,"database_wait","Database unavailable; retrying","error",e)...);time.Sleep(time.Second)};defer db.Close();l,e:=net.Listen("tcp",":"+c.Port);if e!=nil{slog.Error("listen_failed",fields(ctx,"listen_failed","Listen failed","error",e)...);os.Exit(1)};g:=grpc.NewServer(grpc.ChainUnaryInterceptor(recoverer,logger));inventoryv1.RegisterInventoryServiceServer(g,&server.Server{DB:db});h:=health.NewServer();healthpb.RegisterHealthServer(g,h);reflection.Register(g);go g.Serve(l);slog.Info("service_started",fields(ctx,"service_started","Inventory service started")...);ch:=make(chan os.Signal,1);signal.Notify(ch,syscall.SIGTERM,syscall.SIGINT);<-ch;g.GracefulStop()}
