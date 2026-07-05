import strawberry
from strawberry.fastapi import GraphQLRouter
from typing import Optional, List
from app.api.graphql.types import ProductType, OrderType, UserType
from app.api.graphql.resolvers import get_products, get_product, get_orders, get_order, get_current_user_info


@strawberry.type
class Query:
    @strawberry.field
    async def products(self, page: int = 1, page_size: int = 20, category: Optional[str] = None) -> List[ProductType]:
        return await get_products(page, page_size, category)

    @strawberry.field
    async def product(self, slug: str) -> Optional[ProductType]:
        return await get_product(slug)

    @strawberry.field
    async def orders(self, page: int = 1, page_size: int = 20) -> List[OrderType]:
        return await get_orders(page, page_size)

    @strawberry.field
    async def order(self, order_id: str) -> Optional[OrderType]:
        return await get_order(order_id)

    @strawberry.field
    async def me(self) -> Optional[UserType]:
        return await get_current_user_info()


schema = strawberry.Schema(query=Query)
graphql_app = GraphQLRouter(schema)
