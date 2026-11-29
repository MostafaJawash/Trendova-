package observability

import "context"

type correlationKey struct{}
func WithCorrelationID(ctx context.Context, id string) context.Context { return context.WithValue(ctx, correlationKey{}, id) }
func CorrelationID(ctx context.Context) string { v,_:=ctx.Value(correlationKey{}).(string); return v }
