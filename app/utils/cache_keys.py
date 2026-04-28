def parts_list_key(user_id: int, page: int, limit: int) -> str:
    return f"wp:parts:user:{user_id}:list:page:{page}:limit:{limit}"


def part_item_key(user_id: int, part_id: int) -> str:
    return f"wp:parts:user:{user_id}:item:{part_id}"


def parts_list_pattern(user_id: int) -> str:
    return f"wp:parts:user:{user_id}:list:*"


def user_profile_key(user_id: int) -> str:
    return f"wp:users:profile:{user_id}"


def access_jti_key(user_id: int, jti: str) -> str:
    return f"wp:auth:user:{user_id}:access:{jti}"
